import os
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.resources.base import Check, Resource, State
from engine.system.shell import System

NAME_COMMAND = "dotfiles-sync"


@dataclass
class CommandResource(Resource):
    """A launcher of the installer on Windows, where there is no shell function for it like on Linux."""

    phase: ClassVar[str] = "command"
    writes_directly: ClassVar[bool] = True
    folder: Path
    script: Path
    system: System

    def label(self) -> str:
        return f"{NAME_COMMAND} in {self.folder}"

    def check(self) -> Check:
        for path, content in self._files().items():
            if not path.is_file():
                return Check(State.NEW)
            if path.read_bytes() != content.encode("utf-8"):
                return Check(State.CHANGE)
        return Check(State.OK if self._on_path() else State.CHANGE, "" if self._on_path() else "the folder is not on the PATH")

    def apply(self) -> str:
        self.folder.mkdir(parents=True, exist_ok=True)
        for path, content in self._files().items():
            path.write_bytes(content.encode("utf-8"))
        if not self._on_path():
            self.system.run(self.system.platform.path_add(str(self.folder)))
            return f"added {NAME_COMMAND}, open a new terminal to use it"
        return f"added {NAME_COMMAND}"

    def _files(self) -> dict:
        """PowerShell and cmd run the .cmd file, Git Bash runs the one without an extension."""
        return {
            self.folder / f"{NAME_COMMAND}.cmd": f'@python "{self.script}" %*\r\n',
            self.folder / NAME_COMMAND: f'#!/bin/sh\nexec python "{self.script.as_posix()}" "$@"\n',
        }

    def _on_path(self) -> bool:
        _, output = self.system.query(self.system.platform.path_query())
        entries = {os.path.normcase(os.path.normpath(entry)) for entry in output.strip().split(";") if entry}
        return os.path.normcase(os.path.normpath(self.folder)) in entries
