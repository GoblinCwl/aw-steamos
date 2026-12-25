# AW SteamOS

**在 Steam Deck 上查看今天玩了什么、玩了多久，以及哪些时间是在挂机。**

[English](README.en.md) · [下载 ActivityWatch.zip](https://github.com/GoblinCwl/aw-steamos/releases/latest/download/ActivityWatch.zip) · [版本记录](CHANGELOG.md) · [反馈问题](https://github.com/GoblinCwl/aw-steamos/issues)

AW SteamOS 将 [ActivityWatch](https://activitywatch.net/) 接入 SteamOS。在 Decky 侧边栏查看今天的游戏模式排行，在本机 Web 页面查看时间线和桌面活动。首次安装默认只在本机记录，无需配置同步服务器。
<p align="center">
  <img src="docs/images/activitywatch-panel.png" width="360" alt="Steam Deck 上的 ActivityWatch 面板，展示 Steam 和 Kodi 的当日活跃时长及四项组件状态">
  <br>
  <sub>实机截图 · 图中已启用同步，首次安装默认关闭。</sub>
</p>

| 你想知道什么 | 去哪里看 |
| --- | --- |
| 今天在哪些游戏和应用上花的时间最多？ | 打开 **Decky → ActivityWatch**，默认显示前 5 名。每条横线表示该应用占今天游戏模式活跃时间的比例。 |
| 同一个模拟器里分别玩了哪些游戏？ | 点击地球图标打开 **ActivityWatch Web**，查看窗口记录中的标题。面板按模拟器合计。 |
| 挂机有没有算进游戏时间？ | 在 Web 的时间线查看空闲记录。面板排行已经扣除了被标为空闲的时段。 |

## 快速开始

需要 x86_64 SteamOS、默认的 `deck` 用户和已安装的 [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader)。请预留 **420 MiB** 空间，确保本机 **5600** 端口可用。

1. 在 Steam Deck 上下载 [ActivityWatch.zip](https://github.com/GoblinCwl/aw-steamos/releases/latest/download/ActivityWatch.zip)，保留 ZIP 原文件。Release 页面中的 **Source code** 是源码包。
2. 在 Decky 设置中启用开发者模式，进入开发者选项，从本地文件安装刚下载的 ZIP。
3. 回到右侧快捷菜单，打开 **Decky → ActivityWatch**，选择 **安装并开始记录**。此时才会下载 [ActivityWatch v0.14.4](https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4) 官方 Linux 包（约 194 MiB）。安装器校验大小和 SHA-256 后，仅提取本地服务和同步程序。
4. 等待面板显示排行和组件状态。正常操作一会儿，点击刷新查看第一条记录。首次安装后 `aw-sync` 显示「未运行」是正常的。

> **希望重启后继续记录？** 打开扳手图标，开启「登录时启动」。初次安装会立即开始记录，默认关闭登录自启和跨设备同步。

## 日常使用

面板顶部从左到右依次为 **刷新、设置、打开 Web、启动或停止记录**。在 Deck 上也可以直接访问 <http://127.0.0.1:5600/>。停止记录会同时关闭本地 Web 服务。

| 设置 | 默认值 | 可选范围 |
| --- | --- | --- |
| 无操作多久后视为空闲 | 3 分钟 | 1、3、5、10、15、30 分钟 |
| 面板刷新间隔 | 6 秒 | 4、6、10、15、30、60 秒 |
| 排行数量 | 5 项 | 1、3、5、10 项或隐藏 |
| 组件状态 | 显示 | 显示或隐藏 |

隐藏排行或组件状态后，后台仍会记录。采集器约每 4 秒采样一次，调整面板刷新间隔只影响显示。

### 时间怎么算？

面板从 **Deck 本地时间零点** 开始，按应用累加同时满足「游戏模式前台」和「活跃」的时段。Steam 菜单和非游戏应用也可能上榜。桌面活动可在 Web 中查看。

例如，游戏在前台运行 30 分钟，其中最后 10 分钟没有操作，也没有可识别的媒体播放。按默认 3 分钟阈值，前 3 分钟仍计为活跃，后 7 分钟计为空闲，排行约增加 **23 分钟**。

- **手柄和串流**。持续按住按键、扳机或推动摇杆会保持活跃。采集器会过滤 Steam Link 的部分保活信号。识别为 CloudArc 的会话只靠持续视频解码不会保持活跃。
- **视频和音乐**。前台应用或其子进程的可识别媒体播放可以延长活跃时间。同一浏览器进程树中的后台标签页可能被计入，部分没有媒体标识的播放也可能漏记。
- **游戏名称**。Steam 游戏优先使用本地缓存的简体中文标题。非 Steam 游戏读取快捷方式名称。根据启动参数可识别 melonDS、mGBA、Lime3DS、Eden、Cemu、Waydroid 和 CloudArc 等。

## 升级与卸载

**从 v1.0.0 升级需要两步。** 先在 Decky 安装新版 ZIP，再打开 **设置 → 组件管理 → 重新安装组件**。第二步才会更新独立运行的采集器，包括 Steam Link 和 CloudArc 的空闲检测修复。

| 操作 | 会发生什么 |
| --- | --- |
| 安装新版 ZIP | 更新 Decky 面板和插件后端，识别已有组件。 |
| 检查上游更新 | 查询 ActivityWatch 的最新版本。安装器仍使用当前插件支持的固定版本。 |
| 重新安装组件 | 重新下载官方包，替换程序和采集器，重启正在运行的服务。保留已有服务配置。自行修改的采集器文件会被覆盖。 |
| 卸载运行组件 | 停止并移除组件和用户服务。保留历史记录、偏好和同步目录。 |

完整卸载时，**先卸载运行组件，再从 Decky 移除插件**。只删除面板会留下后台服务。

<details>
<summary>数据、隐私与旧版迁移</summary>

游戏模式和桌面共用 `aw-watcher-window_<主机名>`。游戏模式记录应用、标题、模式及可用的 AppID。KDE 桌面只采集应用类别，省略文档标题。空闲状态写入 `aw-watcher-steamos-afk_<主机名>`。采集器不会保存按键内容。

新安装的服务监听 `127.0.0.1:5600`。旧安装可能保留 `0.0.0.0:5600`，可用 `systemctl --user cat aw-server-rust` 核对。避免将活动记录接口暴露给不可信网络。

更早使用独立游戏存储桶的版本需要单独合并窗口历史并迁移 AFK 桶。安装器不会自动改写历史。迁移前请先导出数据，已经合并的设备无需重复处理。

</details>

<details>
<summary>可选同步 · 使用 Syncthing 将记录推送到其他设备</summary>

仅在需要跨设备汇总时配置。先通过 Syncthing 将 `~/ActivityWatchSync` 共享给可信设备，确认目录下存在 `.stfolder`。在 Deck 的普通用户终端运行以下命令。

```bash
systemctl --user enable --now aw-sync.service
```

`aw-sync` 以仅推送模式将记录导出到共享目录。Syncthing 负责传输文件，共享方向和接收端的 ActivityWatch 导入需要另行配置。无需直接同步正在使用的数据库。

要关闭自动推送，执行 `systemctl --user disable --now aw-sync.service`。已共享的文件会保留。

</details>

## 常见问题

**安装失败，应该先检查什么？**

确认 Deck 可以访问 GitHub Releases、剩余空间足够，并检查是否有其他 ActivityWatch 实例占用 5600 端口。下载或校验失败后可以直接重试。

**为什么 AFK 显示「运行中」，我却已经挂机了？**

这一行表示采集器正在上报空闲状态。要判断当前是否空闲，在 Web 中查看 AFK 存储桶的最新事件，`afk` 表示空闲，`not-afk` 表示活跃。

**为什么 Web 有记录，面板排行却为空？**

先确认当天有游戏模式下的活跃记录，再检查「显示应用排行」和「排行数量」。如果显示「暂时无法读取排行」，请确认本地 Web 能打开，并检查下面的服务日志。

<details>
<summary>诊断命令、运行依赖与文件位置</summary>

```bash
systemctl --user status aw-server-rust aw-watcher-steamos
journalctl --user -u aw-server-rust -u aw-watcher-steamos -n 40 --no-pager
```

提交 [Issue](https://github.com/GoblinCwl/aw-steamos/issues) 时请附上 SteamOS 和插件版本、游戏或桌面模式、是否串流、复现步骤和相关日志。分享前请遮盖主机名、私人应用标题及其他个人信息。

| 路径 | 用途 |
| --- | --- |
| `~/.local/lib/decky-activitywatch/` | 上游程序和独立采集器 |
| `~/.config/systemd/user/` | 用户服务和启动目标 |
| `~/.local/state/decky-activitywatch/` | 插件偏好、当前状态和安装锁 |
| `~/ActivityWatchSync/` | 可选的同步目录 |

基础环境需要 Python 3.11+、systemd 用户会话、xprop、loginctl 和 pgrep。X11 桌面依赖 libX11 和 libXss。KDE Plasma 6 Wayland 依赖 python-dbus、python-gobject、KWin 脚本接口和 ext_idle_notifier_v1。媒体检测按可用性使用 fuser、busctl 和 pw-dump。部分原生 Wayland 输入可能无法通过 XWayland 被检测到。

</details>

<details>
<summary>从源码构建与离线安装</summary>

在仓库根目录使用 Node.js 18+、pnpm 9 和 Python 3.11+ 构建。

```bash
pnpm install --frozen-lockfile
pnpm test
python3 package-plugin.py
```

打包脚本会构建前端，输出 `ActivityWatch.zip`。插件包不含上游二进制文件。

如需离线安装运行组件，在 Deck 上准备本项目源码和已核验的官方 Linux 包。用普通用户在仓库根目录运行下列命令，参数为同时包含 `aw-server-rust` 和 `aw-sync` 的目录绝对路径。随后通过 Decky 安装插件 ZIP。

```bash
./install-local.sh /absolute/path/to/activitywatch/aw-server-rust
```

</details>

## 许可与致谢

本项目采用 [BSD-3-Clause](LICENSE) 许可证。感谢 [ActivityWatch](https://github.com/ActivityWatch/activitywatch) 和 [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader)。本项目由社区独立维护，上游组件适用各自的许可证。
