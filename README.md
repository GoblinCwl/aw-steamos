# AW SteamOS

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

1. 从 [ActivityWatch 官方发行页](https://github.com/ActivityWatch/activitywatch/releases) 获取 Linux x86_64 版并解压。当前使用 v0.14.4，仓库不包含上游二进制。
2. 在仓库根目录执行下列命令，参数指向同时包含 `aw-server-rust` 和 `aw-sync` 可执行文件的目录。

```bash
./install-local.sh /absolute/path/to/activitywatch/aw-server-rust
python3 package-plugin.py
```

3. 通过 Decky 开发者选项从本地安装生成的 `ActivityWatch.zip`。插件前端源码位于 `dist/index.js`，无需 Node 构建。面板按钮从左到右为刷新、设置、打开 Web、启停记录。

**网络注意事项**：此版本保留个人部署配置，服务监听所有 IPv4 接口的 5600 端口，默认没有登录保护。只需本机访问时，安装前将 `services/aw-server-rust.service` 中的 `0.0.0.0` 改为 `127.0.0.1`。限制外部访问请使用防火墙。个人 CORS 配置、活动数据和设备 ID 均未提交。

## 可选同步

先将 Syncthing 文件夹设在 `~/ActivityWatchSync`，确认存在 `.stfolder` 且共享对象正确。以下命令启用仅推送模式，默认每五分钟导出一次。Syncthing 的共享方向需要另行配置。

```bash
systemctl --user enable --now aw-sync.service
```

## 维护

```bash
python3 -m unittest -v
systemctl --user status aw-server-rust aw-watcher-steamos
journalctl --user -u aw-watcher-steamos -n 40
```

升级时重新运行安装和打包命令，再通过 Decky 安装新 ZIP。插件 ZIP 不包含采集器或后台服务。卸载时先在 Decky 移除插件，再执行以下命令。保留历史、设置和同步目录。

```bash
systemctl --user disable --now aw-sync.service deck-activitywatch.target
rm -f ~/.config/systemd/user/{aw-sync.service,aw-server-rust.service,aw-watcher-steamos.service,deck-activitywatch.target}
systemctl --user daemon-reload
rm -f ~/.local/lib/decky-activitywatch/{aw-sync,aw-server-rust,watcher.py}
```

### 媒体播放与空闲检测

手柄输入由独立线程监听，避免连续操作时 Linux 手柄事件队列溢出。初始化事件和小幅摇杆漂移不计入活动。仅在本机 status.json 中保留距最近一次手柄活动的秒数（pad_idle_s），不记录按键内容。

媒体检测分别使用 `fuser`、`busctl` 和 `pw-dump`，缺少某个工具时跳过对应检测。游戏模式和桌面模式每约 16 秒检查一次系统媒体活动。GPU 视频解码计数增长、MPRIS 报告正在播放，或 PipeWire 正在运行带有音乐、电影、视频、有声书角色的输出流时，都会重置空闲计时。播放结束后沿用面板设置的空闲时长。活动时间仍归到前台应用。

后台解码也会延长活跃时间。缺少媒体角色和 MPRIS 状态的纯音频或软件解码视频可能无法识别。未标注类型的普通音频流不会单独触发。

### 已知限制

游戏识别依赖 Steam 本地缓存格式及 Gamescope 属性。同一设备共用一个 currentwindow 桶。Decky 仅统计 mode 为 gamescope 的事件，官方 Web 可同时查询桌面与游戏活动。AFK 状态行显示采集器上报是否正常。
