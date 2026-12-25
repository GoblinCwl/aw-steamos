# AW SteamOS

[中文说明](README.md) · [Releases](https://github.com/GoblinCwl/aw-steamos/releases/latest)

An unofficial ActivityWatch integration for Steam Deck. The Chinese-language Decky panel shows today's active Gaming Mode time by app. The watcher also records KDE application classes without document titles. Idle time is excluded from rankings. Steam Link keepalives and CloudArc video playback are filtered when detecting inactivity.

## Setup

Use x86_64 SteamOS with the standard deck account, Decky Loader, Python 3.11+, systemd user services, xprop, loginctl and pgrep. Port 5600 must be available. Optional KDE and media dependencies are listed in the [Chinese guide](README.md).

1. Install **ActivityWatch.zip** from the latest release using Decky's developer menu. Keep the archive zipped.
2. Open **ActivityWatch** in the quick access menu. Choose **安装并开始记录** (install and start tracking). Allow 420 MiB free. This downloads the official [v0.14.4 Linux archive](https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4) (~194 MiB), verifies its size and SHA-256, and extracts only aw-server-rust and aw-sync.
3. Recording starts locally. Open <http://127.0.0.1:5600/> to view activity. Login startup and sync are off by default. The sync service requires a separately configured Syncthing folder. Activity history may contain sensitive application names and game titles.

## Upgrades and removal

Installing a new plugin ZIP leaves existing user services in place. To update the watcher, open settings → 组件管理 → 重新安装组件 (reinstall). This replaces local program files and restarts running services. Existing service settings are preserved. Check older installations for an all-interface binding on port 5600. Keep the API off untrusted networks. The update check only reports the latest upstream release.

Choose 卸载运行组件 (remove components) **before** removing the Decky panel to stop and remove the services. This keeps activity history, preferences and sync files.

Build with Node.js 18+, pnpm 9 and Python 3.11+. Run `pnpm install --frozen-lockfile`, `pnpm test` and `python3 package-plugin.py`. The [BSD-3-Clause license](LICENSE) covers this project. Upstream binaries are downloaded separately under their respective licenses.
