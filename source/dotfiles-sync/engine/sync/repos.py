import os
from pathlib import Path

from engine.globals.config import DIRS_IGNORED, DIRS_PRUNED


def find_repos(works: Path, skipped: tuple = (), skipped_names: tuple = ()) -> list:
    """The folders under works that hold a `.git`, as paths relative to works, without going inside a repo or a `_` folder."""
    found = []
    for root, dirs, _ in os.walk(works):
        relative = Path(root).relative_to(works).as_posix()
        if ".git" in dirs:
            named_out = any(part in Path(root).name for part in skipped_names)
            if relative != "." and relative not in skipped and not named_out:
                found.append(relative)
            dirs[:] = []
            continue
        dirs[:] = sorted(name for name in dirs if name not in DIRS_PRUNED and name not in DIRS_IGNORED)
    return sorted(found)
