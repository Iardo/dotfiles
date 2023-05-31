import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.resources.base import Check, Resource, State


@dataclass
class SeedResource(Resource):
    """A starting copy of a file the app rewrites by itself, so it cannot be a link."""

    phase: ClassVar[str] = "seeds"
    writes_directly: ClassVar[bool] = True
    src: Path
    dest: Path

    def label(self) -> str:
        return str(self.dest)

    def check(self) -> Check:
        return Check(State.OK if os.path.lexists(self.dest) else State.NEW)

    def apply(self) -> str:
        self.dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.src, self.dest)
        return f"seeded {self.dest}"
