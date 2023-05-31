#!/usr/bin/env python3
# Deletes every Claude Code session of a repo except the ones running right now, after listing them and asking for confirmation.
# The repo is the first argument, or the current folder. A running session has a file <config dir>/sessions/<pid>.json whose process is alive, every ~/.claude* config dir is checked.

import json
import os
import re
import shutil
import sys
from pathlib import Path

DIR_CLAUDE = Path.home() / ".claude"


def is_alive(pid: str) -> bool:
    try:
        os.kill(int(pid), 0)
    except (OSError, ValueError):
        return False
    return True


repo = Path(sys.argv[1] if len(sys.argv) > 1 else os.getcwd()).resolve()
dir_project = DIR_CLAUDE / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo))

if not dir_project.is_dir():
    sys.exit(f"no sessions for {repo}, {dir_project} does not exist")

ids_active = set()
for file in Path.home().glob(".claude*/sessions/*.json"):
    if not is_alive(file.stem):
        continue
    id_active = json.loads(file.read_text()).get("sessionId")
    print(f"running {id_active} pid {file.stem}")
    ids_active.add(id_active)

to_delete = []
for file in sorted(dir_project.glob("*.jsonl")):
    if file.stem in ids_active:
        print(f"keep    {file.stem}")
    else:
        print(f"delete  {file.stem}")
        to_delete.append(file.stem)

if not to_delete:
    print("nothing to delete")
    sys.exit(0)

if input(f"Delete {len(to_delete)} sessions? [y/N] ") != "y":
    print("cancelled")
    sys.exit(0)

for name in to_delete:
    (dir_project / f"{name}.jsonl").unlink()
    for folder in (dir_project / name, DIR_CLAUDE / "session-env" / name):
        shutil.rmtree(folder, ignore_errors=True)
print(f"deleted {len(to_delete)} sessions")
