import json
import threading
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Optional

from engine.globals.errors import CommandError
from engine.resources.base import Check, Resource, State
from engine.system.shell import System

SUFFIX_VSIX = ".vsix"


class CodeEditor:
    """The command of VS Code and what it has installed, asked once for every extension."""

    def __init__(self, system: System, home: Path):
        self.system = system
        self.home = home
        self._installed: Optional[dict] = None
        self._lock = threading.Lock()

    def program(self) -> Optional[str]:
        """An installer of this same run has not reached the PATH yet, so its usual folder is looked at too."""
        usual = self.home / "AppData" / "Local" / "Programs" / "Microsoft VS Code" / "bin" / "code.cmd"
        return self.system.which("code") or (str(usual) if usual.is_file() else None)

    def installed(self) -> dict:
        """Ids in lower case and their versions, empty while there is no VS Code."""
        with self._lock:
            if self._installed is None:
                program = self.program()
                if not program:
                    return {}
                code, output = self.system.query([program, "--list-extensions", "--show-versions"])
                if code != 0:
                    raise CommandError(f"'{program} --list-extensions' exited with {code}", code)
                rows = [line.strip().lower().split("@") for line in output.splitlines() if "@" in line]
                self._installed = dict(rows)
            return self._installed

    def install(self, what: str) -> None:
        program = self.program()
        if not program:
            raise CommandError("VS Code is not installed, its extensions wait for it")
        self.system.run([program, "--install-extension", what, "--force"])
        self._installed = None


def vsix_identity(path: Path) -> tuple:
    with zipfile.ZipFile(path) as archive:
        package = json.loads(archive.read("extension/package.json"))
    return f"{package['publisher']}.{package['name']}".lower(), package["version"].lower()


@dataclass
class ExtensionResource(Resource):
    """An extension of VS Code, by its id in the marketplace, with `@version` to pin it, or by the path of a .vsix file."""

    phase: ClassVar[str] = "extensions"
    name: str
    path: Optional[Path]
    editor: CodeEditor

    def label(self) -> str:
        return str(self.path) if self.path else self.name

    def check(self) -> Check:
        if not self.path:
            identifier, _, version = self.name.lower().partition("@")
        elif not self.path.is_file():
            return Check(State.SKIP, "the file is not there yet")
        else:
            identifier, version = vsix_identity(self.path)
        installed = self.editor.installed().get(identifier)
        if installed is None:
            return Check(State.NEW)
        return Check(State.OK) if not version or installed == version else Check(State.CHANGE, f"{installed} is installed")

    def apply(self) -> str:
        self.editor.install(str(self.path or self.name))
        return f"installed {self.label()}"
