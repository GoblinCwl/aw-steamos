"""Install as the desktop user. All network and file names are fixed here."""
import fcntl
import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
BIN = HOME / ".local/lib/decky-activitywatch"
UNITS = HOME / ".config/systemd/user"
STATE = HOME / ".local/state/decky-activitywatch"
TARGET = "deck-activitywatch.target"
FILES = ("aw-server-rust", "aw-sync")
SERVICES = ("aw-server-rust.service", "aw-sync.service", "aw-watcher-steamos.service", TARGET)
VERSION = "0.14.4"
URL = f"https://github.com/ActivityWatch/activitywatch/releases/download/v{VERSION}/activitywatch-v{VERSION}-linux-x86_64.zip"
SIZE = 203843451
DIGEST = "e4cf1090319ce8391f4e2e74912e6fa79daafc3b00e35de6ef0147a064e6ca80"


def progress(text):
    print(text, flush=True)


def system(*args, check=True):
    return subprocess.run(["systemctl", "--user", *args], check=check,
                          stdout=subprocess.DEVNULL, timeout=25).returncode == 0


def download(dest):
    progress("正在连接 GitHub…")
    digest = hashlib.sha256()
    total = 0
    last = -1
    with urllib.request.urlopen(URL, timeout=45) as response, dest.open("wb") as out:
        if not response.geturl().startswith("https://"):
            raise ValueError("下载地址不安全")
        while chunk := response.read(512 * 1024):
            total += len(chunk)
            if total > SIZE:
                raise ValueError("下载大小异常")
            digest.update(chunk)
            out.write(chunk)
            percent = total * 100 // SIZE
            if percent != last:
                progress(f"下载 ActivityWatch {percent}%")
                last = percent
    progress("正在校验 SHA-256…")
    if total != SIZE or digest.hexdigest() != DIGEST:
        raise ValueError("文件校验失败，请重试")


def extract(archive, dest):
    with zipfile.ZipFile(archive) as z:
        for name in FILES:
            member = z.getinfo("activitywatch/aw-server-rust/" + name)
            if not 0 < member.file_size <= 80 * 1024**2:
                raise ValueError("组件大小异常")
            with z.open(member) as src, (dest / name).open("wb") as out:
                shutil.copyfileobj(src, out)


def managed():
    for name in SERVICES:
        path = UNITS / name
        if path.is_symlink():
            raise ValueError("检测到外部服务链接，请手动检查")
        if path.exists():
            signature = "aw-watcher-steamos.service" if name == TARGET else "/.local/lib/decky-activitywatch/"
            if signature not in path.read_text():
                raise ValueError("检测到其他同名服务，已停止")


def replace(src, dest, mode):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        shutil.copyfile(src, path)
        path.chmod(mode)
        path.replace(dest)
    finally:
        path.unlink(missing_ok=True)


def ready():
    for _ in range(20):
        try:
            with urllib.request.urlopen("http://127.0.0.1:5600/api/0/info", timeout=1) as r:
                if json.load(r) and all(system("is-active", name, check=False) for name in
                                        ("aw-server-rust.service", "aw-watcher-steamos.service")):
                    return
        except (OSError, ValueError):
            pass
        time.sleep(.5)
    raise ValueError("服务未就绪，请检查 5600 端口和用户服务日志")


def deploy(stage, fresh):
    managed()
    active = system("is-active", TARGET, check=False)
    if not active:
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", 5600)) == 0:
                raise ValueError("5600 端口已被占用，请先关闭其他 ActivityWatch")
    changes = [(stage / n, BIN / n, 0o755) for n in FILES]
    changes += [(ROOT / n, BIN / n, 0o755) for n in ("watcher.py", "kde.py")]
    changes += [(ROOT / "services" / n, UNITS / n, 0o644) for n in SERVICES
                if not (UNITS / n).exists()]
    saved = []
    progress("正在部署用户服务…")
    try:
        for src, dest, mode in changes:
            if dest.is_symlink():
                raise ValueError("目标为符号链接，请手动检查")
            backup = None
            if dest.exists():
                backup = stage / ("old-" + dest.name)
                shutil.copy2(dest, backup)
            replace(src, dest, mode)
            saved.append((dest, backup))
        system("daemon-reload")
        if fresh or active:
            progress("正在启动并检查本地服务…")
            system("restart", TARGET)
            ready()
    except Exception:
        if fresh and not active:
            system("stop", TARGET, check=False)
        for dest, backup in reversed(saved):
            if backup is None:
                dest.unlink(missing_ok=True)
            else:
                replace(backup, dest, backup.stat().st_mode & 0o777)
        system("daemon-reload", check=False)
        if active:
            system("restart", TARGET, check=False)
        raise


def remove():
    managed()
    for name in ("aw-sync.service", TARGET):
        if (UNITS / name).exists():
            system("disable", "--now", name)
    for name in SERVICES[:3]:
        if (UNITS / name).exists():
            system("stop", name)
    for name in SERVICES:
        (UNITS / name).unlink(missing_ok=True)
    for name in (*FILES, "watcher.py", "kde.py"):
        (BIN / name).unlink(missing_ok=True)
    system("daemon-reload")


def run(action):
    if os.getuid() == 0 or platform.machine() != "x86_64":
        raise ValueError("请在 x86_64 SteamOS 用户会话运行")
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / "setup.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "remove":
            remove()
            progress("组件已卸载，历史、设置和同步目录已保留")
        elif action == "check":
            with urllib.request.urlopen("https://api.github.com/repos/ActivityWatch/activitywatch/releases/latest", timeout=15) as response:
                tag = json.load(response)["tag_name"]
            progress(f"上游 {tag} · 本插件支持 v{VERSION}")
        elif action == "install":
            fresh = not (UNITS / TARGET).exists()
            if shutil.disk_usage(STATE).free < 420 * 1024**2:
                raise ValueError("请至少预留 420 MiB 空间")
            with tempfile.TemporaryDirectory(dir=STATE) as tmp:
                stage = Path(tmp)
                download(stage / "aw.zip")
                extract(stage / "aw.zip", stage)
                deploy(stage, fresh)
            progress("安装完成")
        else:
            raise ValueError("未知操作")


if __name__ == "__main__":
    try:
        run(sys.argv[1])
    except ValueError as exc:
        progress(str(exc))
        sys.exit(1)
    except Exception as exc:
        progress(f"操作失败（{type(exc).__name__}），请检查网络和服务后重试")
        sys.exit(1)
