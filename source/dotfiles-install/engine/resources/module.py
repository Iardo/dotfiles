from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.globals.errors import CommandError
from engine.resources.base import Check, Resource, State
from engine.system.shell import System


@dataclass
class ModuleResource(Resource):
    """A PowerShell module of one version, installed for the user with PowerShell 7."""

    phase: ClassVar[str] = "modules"
    name: str
    version: str
    folder: Path
    system: System

    def label(self) -> str:
        return f"{self.name} {self.version}"

    def check(self) -> Check:
        return Check(State.OK if (self.folder / self.name / self.version).is_dir() else State.NEW)

    def apply(self) -> str:
        command = f"Install-PSResource -Name {self.name} -Version {self.version} -Scope CurrentUser -Repository PSGallery -TrustRepository"
        try:
            self.system.run(["pwsh", "-NoProfile", "-Command", command])
        except CommandError:
            # PowerShell can report an error after installing the module, what is on disk decides.
            if self.check().state is not State.OK:
                raise
        return f"installed {self.label()}"
