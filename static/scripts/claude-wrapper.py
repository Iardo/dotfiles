#!/usr/bin/env python3
# The VS Code extension only reads claudeCode.environmentVariables from the user settings, so a per-project value is ignored.
# It starts claude through this wrapper, which picks the account from the folder the session runs in.

import os
import sys
from pathlib import Path

# PWD is not used, VS Code starts this with the PWD of its own launcher and only sets the real folder as the cwd.
folder = Path.cwd().resolve()
if folder.is_relative_to((Path.home() / "works" / "rootstack").resolve()):
    os.environ["CLAUDE_CONFIG_DIR"] = str(Path.home() / ".claude-rootstack")

os.execvp(sys.argv[1], sys.argv[1:])
