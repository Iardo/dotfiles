#!/usr/bin/env python3

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
TASKS = {
    "apply": ("fix what differs from the host", ["source/dotfiles-install/main.py", "apply"]),
    "build": ("make the installer ISO", ["source/dotfiles-image/main.py", "build"]),
    "plan": ("show what differs from the host", ["source/dotfiles-install/main.py", "plan"]),
    "release": ("bump the version or draft a release", ["source/dotfiles-release/main.py"]),
    "test": ("run the tests of every module", ["scripts/pipeline/test.py"]),
}

if len(sys.argv) < 2 or sys.argv[1] not in TASKS:
    for name, (description, _) in TASKS.items():
        print(f"{name:<8} {description}")
    sys.exit(0 if len(sys.argv) < 2 else 2)

script, *args = TASKS[sys.argv[1]][1]
sys.exit(subprocess.call([sys.executable, str(REPO / script), *args, *sys.argv[2:]]))
