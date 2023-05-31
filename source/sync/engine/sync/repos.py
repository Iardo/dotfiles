import os
from pathlib import Path

from engine.globals.config import DIRS_IGNORED, DIRS_PRUNED


def find_repos(works: Path, skipped: tuple = ()) -> list:
    """The folders under works that hold a `.git`, as paths relative to works, without going inside a repo or a `_` folder."""
    found = []
    for root, dirs, _ in os.walk(works):
        relative = Path(root).relative_to(works).as_posix()
        if ".git" in dirs:
            if relative != "." and relative not in skipped:
                found.append(relative)
            dirs[:] = []
            continue
        dirs[:] = sorted(name for name in dirs if name not in DIRS_PRUNED and name not in DIRS_IGNORED)
    return sorted(found)
