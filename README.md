# AW SteamOS

An unofficial [ActivityWatch](https://activitywatch.net/) watcher and Decky panel for SteamOS. See [English setup](README.en.md) · [更新日志](CHANGELOG.md) · [下载](https://github.com/GoblinCwl/aw-steamos/releases/latest)

Steam Deck 上的 ActivityWatch 采集器和 Decky 插件。游戏模式按 Gamescope 画面焦点识别游戏，打开侧边栏时优先保留游戏归属。面板显示当天游戏模式的应用排行、使用时长和组件状态。

## 数据如何记录

| 场景 | 存储桶前缀 | 内容 |
| --- | --- | --- |
| 游戏模式 | `aw-watcher-window` | 应用、标题、AppID（如有）和模式 |
| KDE 桌面（Wayland 和 X11） | `aw-watcher-window` | 窗口类别，省略文档标题 |
| 空闲检测 | `aw-watcher-steamos-afk` | 活跃或空闲，由同一采集器上报 |

Steam 游戏使用安装清单中的应用名，优先读取本地简体中文标题。非 Steam 快捷方式使用库中名称。支持识别 melonDS、mGBA、Lime3DS、Eden、Cemu 等，具体取决于启动参数。面板按应用合计，同一模拟器的不同游戏可在 Web 中按标题查看。

面板默认展示游戏模式使用时长前 5 名。按本地零点划分日期并扣除空闲时间。默认每 4 秒采集，连续 3 分钟未检测到输入或媒体活动时视为空闲。设置页可以调整空闲阈值、面板刷新间隔、排行数量、组件显示和登录自启。

## 安装

适用于用户名为 `deck` 的 SteamOS、systemd 用户会话和 Decky Loader。需要 Python 3、xprop、loginctl、pgrep，X11 桌面还需要 libX11 和 libXss。KDE Plasma 6 Wayland 桌面需要 python-dbus、python-gobject、KWin 脚本接口及 ext_idle_notifier_v1。采集器自动加载临时脚本，仅读取前台应用类别。从分桶版升级时需先合并旧游戏记录并迁移 AFK 桶，安装脚本不会自动改动历史数据。避免同时启动其他占用 5600 端口或写入同名桶的采集器。

1. 下载 Release 附件 **ActivityWatch.zip**，在 Decky Loader 的开发者选项中从本地安装，无需解压。
2. 在右侧 Decky 面板打开 **ActivityWatch**，点击 **安装并开始记录**。仅此时下载 [ActivityWatch v0.14.4](https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4) 官方 Linux x86_64 压缩包（约 194 MiB，至少预留 420 MiB）。校验大小及 SHA-256 后只提取 `aw-server-rust` 和 `aw-sync`。下载失败可重试。
3. 初装完成后立即在本机记录。登录自启和同步默认关闭。面板按钮从左到右为刷新、设置、打开 Web、启停记录。Web 地址为 <http://127.0.0.1:5600/>。

### 升级与卸载

- **从 v1.0.0 升级**时先安装新 ZIP，已有组件会被识别。要更新独立运行的采集器，还需在设置 → 组件管理中选择 **重新安装组件**。这会重新下载固定版本，替换程序并重启已运行的服务。保留已有服务配置和同步设置。自定义采集器代码会被替换。
- **检查上游更新**只查询 GitHub 最新版本。安装器始终使用经过验证的固定版本。程序位于 `~/.local/lib/decky-activitywatch`，用户服务位于 `~/.config/systemd/user`，无需 sudo。
- **卸载**时先在组件管理中选择 **卸载运行组件**，再从 Decky 移除插件。历史记录、偏好和同步目录会保留。单独移除面板会留下后台服务。
- **网络与隐私**。新安装只监听本机。旧版可能仍监听 `0.0.0.0:5600`，可用 `systemctl --user cat aw-server-rust` 核对。请勿将未受保护的活动记录接口暴露到不可信网络。

## 可选同步

需要自行配置 Syncthing。将 `~/ActivityWatchSync` 共享给可信设备，确认目录内已有 `.stfolder`，再执行下列命令开启仅推送模式。Syncthing 的共享方向需单独设置。

```bash
systemctl --user enable --now aw-sync.service
```

## 构建与诊断

使用 Node.js 18+、pnpm 9 和 Python 3.11+。前端源文件为 `src/index.js`。打包脚本会自动构建，生成的 ZIP 仅包含面板、后端、采集器、安装脚本、服务模板和许可证。

```bash
pnpm install --frozen-lockfile
pnpm test
python3 package-plugin.py
```

离线安装可在 Deck 上以普通用户运行 `./install-local.sh /absolute/path/to/activitywatch/aw-server-rust`，指定包含两个已验证可执行文件的目录。此方式由用户自行核验来源。

```bash
systemctl --user status aw-server-rust aw-watcher-steamos
journalctl --user -u aw-watcher-steamos -n 40
```

### 媒体播放与空闲检测

Steam Link 可能同时重置多个输入设备的空闲计时，采集器会过滤这类保活信号。识别为 CloudArc 的会话不会因连续解码视频而保持活跃。

手柄输入由独立线程监听，避免连续操作时 Linux 手柄事件队列溢出。仅监听 udev 标记为游戏控制器的设备。按键、摇杆、扳机持续按住时维持活跃，松开或断开后结束。初始化快照用于恢复按住状态，小幅摇杆漂移不计入活动。仅在本机 status.json 中保留距最近一次手柄活动的秒数（pad_idle_s），不记录按键内容。
游戏模式额外读取 :0、:1 两个 XWayland 显示器的 XSync 空闲时间，取较短值。Steam 界面的触摸、按键、指针按下和滚轮也可触发活动。原生 Wayland 游戏未转发给 XWayland 的操作可能漏判。

Steam 界面导航由 Decky 插件监听 Steam 客户端的手柄事件，兼容通过 Steam 导航的不同控制器。插件仅更新用户运行目录中空文件的修改时间，采集器仅在游戏模式读取它。

媒体检测分别使用 `fuser`、`busctl` 和 `pw-dump`，缺少某个工具时跳过对应检测。游戏和桌面模式下，有持续输入时跳过媒体检测。距空闲阈值只剩 36 秒时开始检查，约每 16 秒一次。到达阈值时再检查一次，进入 AFK 后约每 48 秒一次。手柄、键鼠和 Steam 导航独立检测，恢复操作无需等待媒体轮询。GPU 视频解码计数增长、MPRIS 报告正在播放，或 PipeWire 正在运行带有音乐、电影、视频、有声书角色的输出流时，都会重置空闲计时。播放结束后沿用面板设置的空闲时长。活动时间仍归到前台应用。

仅接受前台窗口所属进程或其子进程的媒体信号。无法识别进程归属时忽略该信号。浏览器同一进程树中的后台标签页仍可能被计入活动。缺少媒体角色和 MPRIS 状态的纯音频或软件解码视频可能无法识别。未标注类型的普通音频流不会单独触发。

### 已知限制

游戏识别依赖 Steam 本地缓存格式及 Gamescope 属性。同一设备共用一个 currentwindow 桶。Decky 仅统计 mode 为 gamescope 的事件，官方 Web 可同时查询桌面与游戏活动。AFK 状态行显示采集器上报是否正常。

## 许可

项目代码采用 [BSD-3-Clause](LICENSE)。ActivityWatch 组件由上游单独发布，适用各自的许可证。本项目与 ActivityWatch 和 Decky 官方无隶属关系。
