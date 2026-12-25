#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
# Use the same service ownership checks and rollback as the panel installer.
python3 -B - "${1:?Pass an absolute ActivityWatch binary directory}" <<'PY'
import os, sys, shutil, tempfile
from pathlib import Path
import setup_aw as aw
if os.getuid() == 0:
    sys.exit("Run as deck, without sudo")
source = Path(sys.argv[1])
if not source.is_absolute():
    sys.exit("Pass an absolute path")
with tempfile.TemporaryDirectory() as tmp:
    stage = Path(tmp)
    for name in aw.FILES:
        binary = source / name
        if not binary.is_file():
            sys.exit("Missing " + name)
        shutil.copyfile(binary, stage / name)
    aw.deploy(stage, not (aw.UNITS / aw.TARGET).exists())
PY
