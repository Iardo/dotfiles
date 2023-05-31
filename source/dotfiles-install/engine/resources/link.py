import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.resources.base import Check, Resource, State


@dataclass
class LinkResource(Resource):
    phase: ClassVar[str] = "links"
    writes_directly: ClassVar[bool] = True
    src: Path
    dest: Path
    backup: bool = False

    def label(self) -> str:
        return str(self.dest)

    def check(self) -> Check:
        if self.dest.is_symlink():
            if Path(os.path.realpath(self.dest)) == self.src.resolve():
                return Check(State.OK)
            return Check(State.CHANGE, "points somewhere else")
        if os.path.lexists(self.dest):
            return Check(State.CONFLICT, "a real file is there, use --backup")
        return Check(State.NEW)

    def pending(self, check: Check) -> bool:
        return super().pending(check) or (check.state is State.CONFLICT and self.backup)

    def apply(self) -> str:
        message = f"linked {self.dest}"
        if self.dest.is_symlink():
            self.dest.unlink()
        elif os.path.lexists(self.dest):
            path_backup = self.dest.with_name(f"{self.dest.name}.bak-{time.strftime('%Y%m%d%H%M%S')}")
            self.dest.rename(path_backup)
            message = f"linked {self.dest} (old one is {path_backup.name})"
        self.dest.parent.mkdir(parents=True, exist_ok=True)
        self.dest.symlink_to(self.src)
        return message
