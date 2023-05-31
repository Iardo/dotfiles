import os
from dataclasses import dataclass
from typing import ClassVar

from engine.globals.errors import CommandError
from engine.resources.base import Check, Resource, State
from engine.system.shell import System


@dataclass
class LoginShellResource(Resource):
    """The shell the user gets when logging in, it takes effect on the next login."""

    phase: ClassVar[str] = "machine"
    user: str
    shell: str
    system: System

    def label(self) -> str:
        return f"shell {self.shell} for {self.user}"

    def check(self) -> Check:
        path = self.system.which(self.shell)
        if path is None:
            return Check(State.CHANGE, f"{self.shell} is not installed yet")
        _, output = self.system.query(["getent", "passwd", self.user])
        current = output.strip().rsplit(":", 1)[-1]
        return Check(State.OK) if os.path.realpath(current) == os.path.realpath(path) else Check(State.CHANGE, f"is {current or 'not set'}")

    def apply(self) -> str:
        path = self.system.which(self.shell)
        if path is None:
            raise CommandError(f"cannot set the shell, '{self.shell}' is not installed")
        real = os.path.realpath(path)
        self.system.run_privileged(["usermod", "--shell", real, self.user])
        return f"shell {real}, it applies from the next login"
