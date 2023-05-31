from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.config.catalog import SetupSpec
from engine.globals.paths import Paths
from engine.resources.base import Check, Resource, State
from engine.system.shell import System


@dataclass
class SetupResource(Resource):
    """A command that counts as done when the file it creates exists, or when its unless command succeeds."""

    phase: ClassVar[str] = "setup"
    app: str
    spec: SetupSpec
    paths: Paths
    system: System

    def label(self) -> str:
        if self.spec.description:
            return f"{self.app} {self.spec.description}"
        return f"{self.app} creates {self.paths.expand_home(self.spec.creates)}"

    def check(self) -> Check:
        if self.spec.unless:
            code, _ = self.system.query(self._shell(self.spec.unless))
            return Check(State.OK if code == 0 else State.NEW)
        return Check(State.OK if self.paths.expand_home(self.spec.creates).exists() else State.NEW)

    def _shell(self, command: str) -> list:
        return self.system.platform.shell_command(command.replace("{repo}", self.paths.root.as_posix()))

    def apply(self) -> str:
        run = self.system.run_privileged if self.spec.admin else self.system.run
        run(self._shell(self.spec.command))
        return f"set up {self.app}"
