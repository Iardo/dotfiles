from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.config.catalog import SetupSpec
from engine.globals.paths import Paths
from engine.resources.base import Check, Resource, State
from engine.system.shell import System


@dataclass
class SetupResource(Resource):
    """A command that runs once, it counts as done when the file it creates exists."""

    phase: ClassVar[str] = "setup"
    app: str
    spec: SetupSpec
    paths: Paths
    system: System

    @property
    def creates(self) -> Path:
        return self.paths.expand_home(self.spec.creates)

    def label(self) -> str:
        return f"{self.app} creates {self.creates}"

    def check(self) -> Check:
        return Check(State.OK if self.creates.exists() else State.NEW)

    def apply(self) -> str:
        self.system.run(["sh", "-c", self.spec.command])
        return f"set up {self.app}"
