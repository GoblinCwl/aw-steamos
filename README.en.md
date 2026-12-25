# AW SteamOS

**See what you played on your Steam Deck today and how much of that time you were active.**

[简体中文](README.md) · [Download ActivityWatch.zip](https://github.com/GoblinCwl/aw-steamos/releases/latest/download/ActivityWatch.zip) · [Changelog](CHANGELOG.md) · [Report a problem](https://github.com/GoblinCwl/aw-steamos/issues)

AW SteamOS brings [ActivityWatch](https://activitywatch.net/) to SteamOS. Open the Decky panel for today's Gaming Mode ranking, or use the local web interface to explore your timeline and desktop sessions. Recording works locally without a sync server.

The **panel is in Simplified Chinese**. This guide includes the labels you need to install and manage it.
<p align="center">
  <img src="docs/images/activitywatch-panel.png" width="360" alt="ActivityWatch on Steam Deck showing active time for Steam and Kodi and the status of four components">
  <br>
  <sub>Captured on Steam Deck with sync enabled. Sync is off by default.</sub>
</p>

| What would you like to know? | Where to look |
| --- | --- |
| Which games and apps took up most of my day? | Open **Decky → ActivityWatch**. Each bar shows the app's share of all active Gaming Mode time today. The panel shows the top five by default. |
| Which games did I play in an emulator? | Select the globe icon and inspect window titles in **ActivityWatch Web**. The panel groups games by emulator. |
| Did I leave a game running while I was away? | Check the idle events in the web timeline. The panel already excludes periods marked as idle. |

## Quick start

Use x86_64 SteamOS with the standard `deck` account and [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader). Allow **420 MiB** of free space and make sure local port **5600** is available.

1. Download [ActivityWatch.zip](https://github.com/GoblinCwl/aw-steamos/releases/latest/download/ActivityWatch.zip) on your Deck. Keep it zipped. The **Source code** archives on the release page are for developers.
2. Enable developer mode in Decky settings. In the developer options, install the ZIP from a local file.
3. Open **Decky → ActivityWatch** in the quick access menu. Choose **安装并开始记录** (install and start recording). This starts the download of the official [ActivityWatch v0.14.4](https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4) Linux archive (~194 MiB). The installer verifies the size and SHA-256 checksum and extracts only the server and sync programs.
4. Once the component list appears, use your Deck for a few moments and refresh the panel. An inactive `aw-sync` is expected on a fresh installation.

> **Want recording to resume after a reboot?** Select the wrench and enable **登录时启动** (start at login). A fresh installation starts recording immediately, with login startup and sync both off by default.

## Using the panel

The four toolbar buttons, from left to right, **refresh the panel, open settings, open the web interface, and start or stop recording**. You can also visit <http://127.0.0.1:5600/> on the Deck. Stopping recording shuts down the local web service too.

| Setting | Default | Options |
| --- | --- | --- |
| 无操作多久后视为空闲 · Idle threshold | 3 minutes | 1, 3, 5, 10, 15 or 30 minutes |
| 面板刷新间隔 · Panel refresh | 6 seconds | 4, 6, 10, 15, 30 or 60 seconds |
| 排行数量 · Ranking size | 5 entries | 1, 3, 5, 10 or hidden |
| 显示组件状态 · Component status | Visible | Visible or hidden |

Hiding the ranking or component list leaves recording on. The watcher samples about every four seconds, independently of the panel refresh interval.

### How time is counted

The ranking starts at **local midnight on the Deck**. It adds up time when an app was in the foreground in Gaming Mode and the watcher marked you as active. The Steam menu and other apps can appear alongside games. Desktop activity is available in the web interface.

For example, suppose a game stays in the foreground for 30 minutes and you spend the last 10 away from the controls, with no detected media playback. At the default three-minute threshold, the watcher counts the first three minutes of inactivity as active and the remaining seven as idle. The ranking gains about **23 minutes**.

- **Controls and streaming.** Holding a button, trigger or stick can keep you active. The watcher filters common Steam Link keepalives. Continuous video decoding alone does not keep a recognized CloudArc session active.
- **Media.** Recognized playback from the foreground app or its child processes can extend active time. Background tabs in the same browser process tree may count. Some players provide too little information for playback detection.
- **Game names.** Steam titles use locally cached Simplified Chinese names when available. Non-Steam titles use shortcut names. Launch arguments help identify melonDS, mGBA, Lime3DS, Eden, Cemu, Waydroid and CloudArc.

## Upgrades and removal

**Upgrading from v1.0.0 takes two steps.** Install the new ZIP in Decky, then open **Settings → 组件管理 → 重新安装组件**. The second step updates the standalone watcher with the Steam Link and CloudArc idle fixes.

| Action | Effect |
| --- | --- |
| Install a new plugin ZIP | Updates the panel and plugin backend and detects existing components. |
| 检查上游更新 · Check upstream | Reports the latest ActivityWatch release. Installation still uses the version verified for this plugin. |
| 重新安装组件 · Reinstall | Downloads the pinned archive again, replaces programs and watcher files, and restarts running services. Existing service settings survive. Local edits to the watcher are overwritten. |
| 卸载运行组件 · Remove components | Stops and removes the programs and user services. Keeps history, preferences and sync files. |

For a full uninstall, **remove the components first, then remove the Decky plugin**. Removing just the panel leaves the services installed.

<details>
<summary>Data, privacy and older installations</summary>

Gaming Mode and KDE share `aw-watcher-window_<hostname>`. Gaming Mode records app, title, mode and AppID when available. KDE records the application class and omits document titles. Idle events go into `aw-watcher-steamos-afk_<hostname>`. The watcher does not store keystrokes.

Fresh installations listen on `127.0.0.1:5600`. Older service files may still bind to `0.0.0.0:5600`. Check with `systemctl --user cat aw-server-rust`. Keep the activity API off untrusted networks.

Early builds with separate game buckets require a manual window history merge and AFK bucket migration. Export data before migrating. The installer leaves existing history untouched. Skip migration if your data is already merged.

</details>

<details>
<summary>Optional sync with Syncthing</summary>

For multi-device reporting, first share `~/ActivityWatchSync` with trusted devices in Syncthing. Confirm that the folder contains `.stfolder`, then run the following as your regular Deck user.

```bash
systemctl --user enable --now aw-sync.service
```

The push-only service exports events into the shared folder. Syncthing transfers the files. Configure the folder direction and ActivityWatch import on the receiving device separately. Keep the live database out of the shared folder.

To stop exporting, run `systemctl --user disable --now aw-sync.service`. Previously shared files remain in place.

</details>

## Troubleshooting

**Installation failed. What should I check?**

Check access to GitHub Releases, free disk space and whether another ActivityWatch instance is listening on port 5600. Retry after a failed download or checksum check.

**Why does AFK say 运行中 (running) while I am away?**

The indicator shows whether the watcher is reporting. Check the latest AFK bucket event in the web interface for your actual state, either `afk` (idle) or `not-afk` (active).

**Why is the ranking empty when the web interface shows events?**

Check for active Gaming Mode events today, then check 显示应用排行 (show ranking) and 排行数量 (ranking size). If you see 暂时无法读取排行 (ranking unavailable), try opening the local web interface and check the service logs below.

<details>
<summary>Diagnostics, dependencies and file locations</summary>

```bash
systemctl --user status aw-server-rust aw-watcher-steamos
journalctl --user -u aw-server-rust -u aw-watcher-steamos -n 40 --no-pager
```

When [reporting an issue](https://github.com/GoblinCwl/aw-steamos/issues), include SteamOS and plugin versions, session mode, whether you were streaming, reproduction steps and relevant logs. Redact hostnames, sensitive titles and other personal details.

| Location | Contents |
| --- | --- |
| `~/.local/lib/decky-activitywatch/` | Upstream programs and standalone watcher |
| `~/.config/systemd/user/` | User services and target |
| `~/.local/state/decky-activitywatch/` | Preferences, current status and setup lock |
| `~/ActivityWatchSync/` | Optional sync folder |

Requires Python 3.11+, a systemd user session, xprop, loginctl and pgrep. X11 desktop tracking uses libX11 and libXss. KDE Plasma 6 Wayland tracking uses python-dbus, python-gobject, KWin scripting and ext_idle_notifier_v1. Media detection uses fuser, busctl and pw-dump when available. Some native Wayland input may be missed by XWayland.

</details>

<details>
<summary>Build from source and install offline</summary>

Use Node.js 18+, pnpm 9 and Python 3.11+ in the repository root.

```bash
pnpm install --frozen-lockfile
pnpm test
python3 package-plugin.py
```

The packaging script builds the frontend and creates `ActivityWatch.zip`. Upstream binaries are distributed separately.

For offline setup, copy the source and a verified official Linux archive to the Deck. Extract the upstream archive. In the project root, run the following as the regular user with the absolute path to the directory containing both `aw-server-rust` and `aw-sync`. Install the plugin ZIP through Decky afterwards.

```bash
./install-local.sh /absolute/path/to/activitywatch/aw-server-rust
```

</details>

## License and credits

This independent community project uses the [BSD-3-Clause license](LICENSE). Thanks to [ActivityWatch](https://github.com/ActivityWatch/activitywatch) and [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader). Upstream components retain their own licenses.
