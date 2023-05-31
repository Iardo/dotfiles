"""Fills the user and the folders of this machine into the files the installer writes, a link cannot do that."""

import getpass
from pathlib import Path
from typing import Mapping

from engine.globals.paths import Paths


def tokens(paths: Paths) -> dict:
    return {"@HOME@": paths.home.as_posix(), "@REPO@": paths.root.as_posix(), "@USER@": getpass.getuser()}


def render(path: Path, values: Mapping[str, str]) -> bytes:
    content = path.read_bytes()
    for token, value in values.items():
        content = content.replace(token.encode(), value.encode())
    return content
