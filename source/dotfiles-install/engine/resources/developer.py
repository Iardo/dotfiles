from dataclasses import dataclass
from typing import ClassVar

from engine.resources.base import Check, Resource, State
from engine.system.shell import System


@dataclass
class DeveloperModeResource(Resource):
    """Windows only lets a normal user create symlinks with Developer Mode on."""

    phase: ClassVar[str] = "developer"
    system: System

    def label(self) -> str:
        return "Developer Mode"

    def check(self) -> Check:
        _, output = self.system.query(self.system.platform.developer_mode_query())
        return Check(State.OK if "0x1" in output.split() else State.NEW)

    def apply(self) -> str:
        self.system.run_privileged(self.system.platform.developer_mode_enable())
        return "enabled Developer Mode"
