# AW SteamOS 1.1.0 · 2026-12-25

## ActivityWatch for SteamOS

- Decky 面板新增一键安装、下载进度和失败重试。初次安装后立即开始本机记录，登录自启和同步默认关闭。
- 设置中可查看组件版本、检查上游更新、重装或卸载组件。卸载保留历史、偏好和同步目录。
- 修复 Steam Link 保活和 CloudArc 持续视频解码导致挂机仍被计为活跃的问题。

下载 **ActivityWatch.zip**，通过 Decky 开发者选项安装。首次点击「安装并开始记录」才会下载官方 ActivityWatch v0.14.4（约 194 MiB，需预留 420 MiB）。新安装仅监听本机。

**旧版升级**请在安装 ZIP 后进入设置 → 组件管理 → 重新安装组件，以更新独立采集器。旧服务的监听地址和同步配置会保留。

Chinese UI. Install **ActivityWatch.zip** through Decky, then select **安装并开始记录**. Existing users should reinstall components in settings to update the watcher. [English guide](https://github.com/GoblinCwl/aw-steamos/blob/v1.1.0/README.en.md).

# AW SteamOS 1.0.0

本次重新发布替换了此前的同名版本。旧安装包不会自动更新。

- 游戏模式和桌面共用一个 `currentwindow` 桶，浏览器活动可与桌面窗口关联。Decky 排行仅统计游戏模式，默认显示前 5 项。
- 支持 KDE Plasma 6 Wayland 和 X11 桌面。桌面仅记录应用类别，省略文档标题。
- 自研空闲检测使用 `aw-watcher-steamos-afk` 桶，保留标准 `afkstatus` 类型。手柄由独立线程监听，修复连续操作时误判空闲的问题。
- Steam 界面通过 Decky 接收导航事件，游戏模式下通过 XSync 补充键鼠和触摸检测。持续按住手柄按键或摇杆时保持活跃，排除虚拟鼠标误报。
- 仅前台应用及其子进程的媒体信号可延长活跃时间。同一浏览器进程树中的后台标签页仍可能被计入。
- 默认空闲阈值为 3 分钟。持续操作时跳过媒体检测，距离阈值 36 秒时启动检测，进入 AFK 后降低检测频率。
- 本地 AW 接口短暂超时时，采集器可继续运行。

## 安装与升级

下载此版本源码，按 README 安装采集器和服务，再通过 Decky 安装附件 `ActivityWatch.zip`。附件仅包含面板。

从旧分桶版升级时，需先将本机的游戏历史合入窗口桶，并迁移旧 AFK 桶。使用同步时还需核对同步库和接收端。安装脚本不会自动迁移历史。已完成迁移的设备无需重复处理。

服务默认监听所有 IPv4 接口的 5600 端口，未启用登录保护。仅需本机访问时，请按 README 调整监听地址。
