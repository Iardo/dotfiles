#!/usr/bin/env python3

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

failed = []
for module in sorted((REPO / "source").iterdir()):
    if not (module / "tests" / "unit").is_dir():
        continue
    print(f"--- {module.name}", flush=True)
    # One process per module, every one of them has its own package named engine.
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(module), str(module / "tests")])}
    command = [sys.executable, "-m", "unittest", "discover", "-s", "tests/unit", "-t", "tests/unit"]
    if subprocess.call(command, cwd=module, env=env):
        failed.append(module.name)

if failed:
    sys.exit(f"failed: {', '.join(failed)}")
