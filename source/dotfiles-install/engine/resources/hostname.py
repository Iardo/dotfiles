from dataclasses import dataclass
from typing import ClassVar

from engine.resources.base import Check, Resource, State
from engine.system.shell import System


@dataclass
class HostnameResource(Resource):
    """The static name of the machine."""

    phase: ClassVar[str] = "machine"
    name: str
    system: System

    def label(self) -> str:
        return f"hostname {self.name}"

    def check(self) -> Check:
        _, output = self.system.query(self.system.platform.hostname_query())
        current = output.strip()
        if current == self.name:
            return Check(State.OK)
        return Check(State.CHANGE, f"is '{current}'" if current else "is not set")

    def apply(self) -> str:
        self.system.run_privileged(self.system.platform.hostname_set(self.name))
        return f"hostname {self.name}, {self.system.platform.hostname_note}"
