import filecmp
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.resources.base import Check, Resource, State
from engine.system.shell import System


@dataclass
class FontResource(Resource):
    """A font installed on Windows for the user, a copy of the file and its name in the registry."""

    phase: ClassVar[str] = "fonts"
    writes_directly: ClassVar[bool] = True
    src: Path
    folder: Path
    system: System

    def label(self) -> str:
        return self.src.name

    def check(self) -> Check:
        dest = self.folder / self.src.name
        if not dest.is_file():
            return Check(State.NEW)
        return Check(State.OK if filecmp.cmp(self.src, dest, shallow=False) else State.CHANGE)

    def apply(self) -> str:
        dest = self.folder / self.src.name
        self.folder.mkdir(parents=True, exist_ok=True)
        if dest.is_file():
            # Windows keeps a loaded font open, it can be renamed but not overwritten.
            dest.rename(dest.with_name(f"{dest.name}.old-{time.strftime('%Y%m%d%H%M%S')}"))
        shutil.copyfile(self.src, dest)
        self.system.run(self.system.platform.font_register(self.src.stem, str(dest)))
        return f"installed font {self.src.name}"
