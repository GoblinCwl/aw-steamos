"""Build a Decky archive with a strict allowlist. No upstream binaries."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import subprocess

root = Path(__file__).resolve().parent
subprocess.run(['node', 'build.mjs'], cwd=root, check=True)
files = ['main.py', 'package.json', 'plugin.json', 'LICENSE', 'dist/index.js',
         'py_modules/setup_aw.py', 'py_modules/watcher.py', 'py_modules/kde.py']
files += ['py_modules/services/' + name for name in (
    'aw-server-rust.service', 'aw-sync.service', 'aw-watcher-steamos.service',
    'deck-activitywatch.target')]
with ZipFile(root / 'ActivityWatch.zip', 'w') as archive:
    for name in sorted(files):
        entry = ZipInfo('ActivityWatch/' + name)
        entry.external_attr = 0o100644 << 16
        archive.writestr(entry, (root / name).read_bytes(), compress_type=ZIP_DEFLATED)
