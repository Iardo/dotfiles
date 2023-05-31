#!/usr/bin/env python3
# gcr only finds the keys that sit directly in ~/.ssh, so every file under ~/.ssh/host gets a link there with the same name.
# A file that already has that name is never replaced.

import os
import sys
from pathlib import Path

DIR_SSH = Path.home() / ".ssh"
DIR_HOST = DIR_SSH / "host"

if not DIR_HOST.is_dir():
    sys.exit(f"{DIR_HOST} does not exist")

for link in DIR_SSH.iterdir():
    if link.is_symlink() and not link.exists() and os.readlink(link).startswith(f"{DIR_HOST}/"):
        link.unlink()

for file in DIR_HOST.rglob("*"):
    if file.is_symlink() or not file.is_file():
        continue
    link = DIR_SSH / file.name
    if link.is_symlink():
        link.unlink()
    elif link.exists():
        print(f"skipped, the name is taken by a real file: {link}", file=sys.stderr)
        continue
    link.symlink_to(file)
