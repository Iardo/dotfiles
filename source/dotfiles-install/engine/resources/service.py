from dataclasses import dataclass
from typing import ClassVar

from engine.resources.base import Check, Resource, State
from engine.system.shell import System

ENABLED = "enabled"
STARTED = "started"
DISABLED = "disabled"


@dataclass
class ServiceResource(Resource):
    """A systemd unit that has to be enabled, enabled and running, or not enabled."""

    phase: ClassVar[str] = "services"
    unit: str
    state: str
    system: System

    def label(self) -> str:
        return f"{self.unit} {self.state}"

    def check(self) -> Check:
        _, enabled = self.system.query(["systemctl", "is-enabled", self.unit])
        is_enabled = enabled.strip() == "enabled"
        if self.state == DISABLED:
            return Check(State.CHANGE if is_enabled else State.OK)
        if not is_enabled:
            return Check(State.NEW)
        if self.state == STARTED:
            _, active = self.system.query(["systemctl", "is-active", self.unit])
            if active.strip() != "active":
                return Check(State.CHANGE, "not running")
        return Check(State.OK)

    def apply(self) -> str:
        command = {ENABLED: ["enable"], STARTED: ["enable", "--now"], DISABLED: ["disable"]}[self.state]
        self.system.run_privileged(["systemctl", *command, self.unit])
        return f"{self.state} {self.unit}"


@dataclass
class GroupResource(Resource):
    """A user that has to belong to a group, it counts from the next login."""

    phase: ClassVar[str] = "services"
    user: str
    group: str
    system: System

    def label(self) -> str:
        return f"{self.user} in {self.group}"

    def check(self) -> Check:
        code, entry = self.system.query(["getent", "group", self.group])
        if code != 0:
            return Check(State.SKIP, "group does not exist")
        members = entry.strip().split(":")[-1].split(",")
        return Check(State.OK if self.user in members else State.NEW)

    def apply(self) -> str:
        self.system.run_privileged(["usermod", "-aG", self.group, self.user])
        return f"added {self.user} to {self.group}, log in again to use it"
