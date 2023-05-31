import tempfile
import unittest
from pathlib import Path
from typing import Sequence

from engine.system.manager import PackageManager
from engine.globals.paths import Paths
from engine.system.platform import platform_for
from engine.system.shell import System


def block(content: str, platform: str = "gnu") -> str:
    """A catalog entry with everything inside one platform block, but `config`, which is shared."""
    shared = [line for line in content.splitlines() if line.startswith("config:")]
    inside = [f"  {line}" for line in content.splitlines() if not line.startswith("config:")]
    return "\n".join([*shared, f"{platform}:" if inside else f"{platform}: {{}}", *inside]) + "\n"


class FakeSystem(System):
    """Records commands instead of running them, and answers queries from a table."""

    def __init__(self, root: bool = False, answers: dict = None, platform: str = "gnu"):
        super().__init__(platform_for(platform), dry_run=False, out=lambda line: None)
        self.commands: list = []
        self._root = root
        self._answers = answers or {}

    def user(self) -> str:
        return "tester"

    def query(self, command: Sequence[str]) -> tuple:
        return self._answers.get(tuple(command), (1, ""))

    def is_root(self) -> bool:
        return self._root

    def which(self, name: str):
        return None

    def run(self, command: Sequence[str], cwd=None, ok_codes=()) -> None:
        self.commands.append(list(command))

    def _run_elevated(self, command: Sequence[str], cwd, ok_codes) -> None:
        self.run(self.platform.elevate(command), cwd=cwd, ok_codes=ok_codes)


class FakeManager(PackageManager):
    def __init__(self, installed: Sequence[str] = (), user_chosen: Sequence[str] = ()):
        self.installed = set(installed)
        self.user_chosen = set(user_chosen)
        self.owner_of: dict = {}
        self.calls: list = []
        self.calls_without_weak_deps: list = []

    def is_installed(self, name: str, listed_as=None) -> bool:
        return name in self.installed

    def install(self, names: Sequence[str], weak_deps: bool = True) -> None:
        self.calls.append(list(names))
        if not weak_deps:
            self.calls_without_weak_deps.append(list(names))
        self.installed.update(names)

    def release_version(self) -> str:
        return "44"

    def user_installed(self) -> list:
        return sorted(self.user_chosen)

    def owners(self, files: Sequence[str]) -> list:
        return sorted({self.owner_of[name] for name in files if name in self.owner_of})


class RepoTestCase(unittest.TestCase):
    """Builds a throwaway repo and home so nothing touches the real machine."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.paths = Paths(root=base / "repo", home=base / "home", system_etc=base / "etc", system_firmware=base / "firmware")
        self.paths.home.mkdir()
        self.paths.system_etc.mkdir()
        self.paths.system_firmware.mkdir()
        for folder in (self.paths.config_app, self.paths.config_etc, self.paths.hosts, self.paths.catalog):
            folder.mkdir(parents=True)

    def write(self, path: Path, content: str = "") -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path
