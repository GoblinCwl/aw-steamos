"""Package only the Decky plugin. Install systemd services separately."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
with ZipFile(root / "ActivityWatch.zip", "w", ZIP_DEFLATED) as archive:
    for name in ("main.py", "package.json", "plugin.json", "dist/index.js"):
        archive.write(root / name, "ActivityWatch/" + name)
