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
        if self.spec.creates:
            return Check(State.OK if Path(self.spec.creates).is_file() else State.NEW)
        code, output = self.system.query(self.spec.version_command)
        found = output.split()
        if code != 0 or not found:
            return Check(State.NEW)
        if _numbers(found[0]) < _numbers(self.spec.version):
            return Check(State.CHANGE, f"has {found[0]}")
        return Check(State.OK)

    def apply(self) -> str:
        self.dest.parent.mkdir(parents=True, exist_ok=True)
        fetch(self.system, self.app, self.spec.url.replace("{version}", self.spec.version), self.spec.sha256, self.dest)
        program = ["msiexec", "/i", str(self.dest)] if self.dest.suffix == ".msi" else [str(self.dest)]
        try:
            self.system.run_privileged([*program, *self.spec.args], ok_codes=(RESTART_REQUIRED,))
        except CommandError:
            # Some installers, like the NVIDIA one, end with an error when they only ask for a restart.
            if self.check().state is not State.OK:
                raise
        if self.check().state is not State.OK:
            raise ConfigError(f"{self.app}: the installer ended but {self.spec.version} is not there, restart and run plan")
        return f"installed {self.app}@{self.spec.version}, restart Windows if it asks"


def _numbers(version: str) -> tuple:
    return tuple(int(part) for part in version.split("."))
