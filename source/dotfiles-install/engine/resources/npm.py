from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Sequence

from engine.resources.base import Check, Resource, State
from engine.system.shell import System


@dataclass
class NpmResource(Resource):
    """A global npm package, installed with sudo only when the npm prefix is outside the home folder."""

    phase: ClassVar[str] = "npm"
    name: str
    system: System
    home: Path

    def label(self) -> str:
        return self.name

    def check(self) -> Check:
        code, _ = self.system.query(["npm", "ls", "--global", "--depth=0", self.name])
        return Check(State.OK if code == 0 else State.NEW)

    def apply(self) -> str:
        return type(self).apply_all([self])[0]

    @classmethod
    def batches(cls, resources: Sequence["NpmResource"]) -> list:
        return [list(resources)]

    @classmethod
    def apply_all(cls, resources: Sequence["NpmResource"]) -> list:
        system, home = resources[0].system, resources[0].home
        _, prefix = system.query(["npm", "config", "get", "prefix"])
        run = system.run if Path(prefix.strip()).is_relative_to(home) else system.run_privileged
        run(["npm", "install", "--global", *[resource.name for resource in resources]])
        return [f"installed {resource.name}" for resource in resources]
