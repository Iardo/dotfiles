import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar, Optional

from engine.config.host import EtcEntry
from engine.config.render import render, tokens
from engine.globals.errors import ConfigError
from engine.globals.paths import Paths
from engine.system.shell import System
from engine.resources.base import Check, Resource, State

# Copied, never linked: SELinux stops system services from reading files labelled as home content.
MODE_FILE = "644"


@dataclass
class EtcFileResource(Resource):
    phase: ClassVar[str] = "etc"
    src: Path
    dest: Path
    system: System
    hook: Optional[str] = None
    anchor: Optional[Path] = None
    values: dict = field(default_factory=dict)

    def label(self) -> str:
        return str(self.dest)

    def check(self) -> Check:
        if not (self.anchor or self.dest.parent).is_dir():
            return Check(State.SKIP, "folder does not exist")
        if self.dest.is_symlink():
            return Check(State.CHANGE, "is a symlink")
        if not self.dest.exists():
            return Check(State.NEW)
        try:
            same = render(self.src, self.values) == self.dest.read_bytes()
        except OSError:
            return Check(State.CHANGE, "cannot read")
        return Check(State.OK if same else State.CHANGE)

    def apply(self) -> str:
        if self.dest.is_symlink():
            self.system.run_privileged(["rm", "-f", str(self.dest)])
        with tempfile.TemporaryDirectory(prefix="dotfiles-etc-") as folder:
            src = self.src
            content = render(self.src, self.values)
            if content != self.src.read_bytes():
                src = Path(folder) / self.src.name
                src.write_bytes(content)
            self.system.run_privileged(self.system.platform.copy_system(str(src), str(self.dest), MODE_FILE))
        if self.system.which("restorecon"):
            self.system.run_privileged(["restorecon", str(self.dest)])
        return f"copied {self.dest}"

    @classmethod
    def from_entry(cls, entry: EtcEntry, paths: Paths, system: System) -> list:
        if entry.path:
            src = paths.config_etc / entry.path
            dest = paths.system_etc / entry.path
        else:
            src = paths.root / entry.src
            dest = Path(entry.dest)
        if not src.exists():
            raise ConfigError(f"etc source '{src.relative_to(paths.root)}' does not exist")

        if src.is_file():
            return [cls(src, dest, system, entry.on_change, values=tokens(paths))]
        pairs = [(file, dest / file.relative_to(src)) for file in sorted(src.rglob("*")) if file.is_file()]
        return [cls(file, target, system, entry.on_change, anchor=dest, values=tokens(paths)) for file, target in pairs]
