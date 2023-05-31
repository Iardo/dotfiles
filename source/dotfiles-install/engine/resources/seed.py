import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from engine.config.render import render
from engine.resources.base import Check, Resource, State


@dataclass
class SeedResource(Resource):
    """A starting copy of a file the app rewrites by itself, so it cannot be a link."""

    phase: ClassVar[str] = "seeds"
    writes_directly: ClassVar[bool] = True
    src: Path
    dest: Path
    values: dict = field(default_factory=dict)

    def label(self) -> str:
        return str(self.dest)

    def check(self) -> Check:
        return Check(State.OK if os.path.lexists(self.dest) else State.NEW)

    def apply(self) -> str:
        self.dest.parent.mkdir(parents=True, exist_ok=True)
        self.dest.write_bytes(render(self.src, self.values))
        return f"seeded {self.dest}"
