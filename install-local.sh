#!/bin/bash
set -euo pipefail
: "${1:?Pass the ActivityWatch binary directory}"
source_dir="$(realpath "$1")"
for name in aw-server-rust aw-sync; do test -f "$source_dir/$name" || exit 1; done
cd "$(dirname "$0")"
bin="$HOME/.local/lib/decky-activitywatch"
units="$HOME/.config/systemd/user"
mkdir -p "$bin" "$units"
install -m755 "$source_dir/aw-server-rust" "$source_dir/aw-sync" watcher.py kde.py "$bin/"
install -m644 services/* "$units/"
systemctl --user daemon-reload
systemctl --user restart deck-activitywatch.target
