#!/usr/bin/env python3
# The Claude of the quake console, it goes on with its last conversation when there is one.
# `claude --continue` exits with an error in a folder without conversations, so it looks first.

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> None:
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
    history = config / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.getcwd())
    command = [shutil.which("claude"), "--dangerously-skip-permissions", "-n", "quake"]
    if any(history.glob("*.jsonl")):
        command.append("--continue")
    sys.exit(subprocess.run(command).returncode)


if __name__ == "__main__":
    main()
