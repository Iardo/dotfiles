from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.config.catalog import DownloadSpec
from engine.globals.errors import CommandError, ConfigError
from engine.resources.base import Check, Resource, State
from engine.resources.tool import fetch
from engine.system.shell import System

# The code of an installer that worked and asks for a restart.
RESTART_REQUIRED = 3010


@dataclass
class InstallerResource(Resource):
    """
    A Windows installer downloaded and run silently with administrator rights.
    With creates it counts as installed when that file exists, so it never upgrades.
    With version_command it also runs when the version the command prints is older than the one of the catalog.
    The downloaded installer is removed once the program is there, one left behind is a change.
    """

    phase: ClassVar[str] = "downloads"
    writes_directly: ClassVar[bool] = True
    app: str
    spec: DownloadSpec
    dest: Path
    system: System

    def label(self) -> str:
        return f"{self.app}@{self.spec.version} installer"

    def check(self) -> Check:
        found = self._installed()
        if found.state is State.OK and self.dest.is_file():
            return Check(State.CHANGE, "its installer was left behind")
        return found

    def _installed(self) -> Check:
        if self.spec.creates:
            return Check(State.OK if Path(self._versioned(self.spec.creates)).is_file() else State.NEW)
        code, output = self.system.query(self.spec.version_command)
        found = output.split()
        if code != 0 or not found:
            return Check(State.NEW)
        if _numbers(found[0]) < _numbers(self.spec.version):
            return Check(State.CHANGE, f"has {found[0]}")
        return Check(State.OK)

    def apply(self) -> str:
        if self._installed().state is State.OK:
            self._remove_installer()
            return f"removed the installer of {self.app}"
        self.dest.parent.mkdir(parents=True, exist_ok=True)
        fetch(self.system, self.app, self.spec.url.replace("{version}", self.spec.version), self.spec.sha256, self.dest)
        program = ["msiexec", "/i", str(self.dest)] if self.dest.suffix == ".msi" else [str(self.dest)]
        try:
            self.system.run_privileged([*program, *(self._versioned(arg) for arg in self.spec.args)], ok_codes=(RESTART_REQUIRED,))
        except CommandError:
            # Some installers, like the NVIDIA one, end with an error when they only ask for a restart.
            if self._installed().state is not State.OK:
                raise
        if self._installed().state is not State.OK:
            raise ConfigError(f"{self.app}: the installer ended but {self.spec.version} is not there, restart and run plan")
        self._remove_installer()
        return f"installed {self.app}@{self.spec.version}, restart Windows if it asks"

    def _remove_installer(self) -> None:
        """And its version and tool folders when nothing else is in them."""
        self.dest.unlink(missing_ok=True)
        for folder in (self.dest.parent, self.dest.parent.parent):
            if any(folder.iterdir()):
                break
            folder.rmdir()

    def _versioned(self, value: str) -> str:
        return value.replace("{version}", self.spec.version)


def _numbers(version: str) -> tuple:
    return tuple(int(part) for part in version.split("."))
