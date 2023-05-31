import hashlib
import os
import shutil
import tarfile
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Optional

from engine.config.catalog import DownloadSpec
from engine.globals.errors import ConfigError
from engine.resources.base import Check, Resource, State
from engine.system.shell import System

SCOPES = ("User", "Machine")


@dataclass
class ToolResource(Resource):
    """
    A download on Windows, kept in a folder per version like C:/Toolchain/<name>/<version>, with its programs on the PATH.
    A version that is already there is used as it is, and the other versions stay on disk but leave the PATH.
    Desktop programs go in C:/Program Files, which only the administrator writes.
    """

    phase: ClassVar[str] = "downloads"
    writes_directly: ClassVar[bool] = True
    app: str
    spec: DownloadSpec
    dest: Path
    system: System
    # The folder of the start menu, where the shortcuts go.
    menu: Optional[Path] = None

    def label(self) -> str:
        return f"{self.app}@{self.spec.version} in {self.dest}"

    def check(self) -> Check:
        if not all(program.is_file() for program in self._programs()):
            return Check(State.NEW)
        entries = {scope: self._entries(scope) for scope in SCOPES}
        listed = {_normal(entry) for found in entries.values() for entry in found}
        if any(_normal(folder) not in listed for folder in self._folders()):
            return Check(State.CHANGE, "not on the PATH")
        if any(self._older(found) for found in entries.values()):
            return Check(State.CHANGE, "another version is on the PATH")
        if self._missing_shortcuts():
            return Check(State.CHANGE, "no shortcut in the start menu")
        return Check(State.OK)

    def apply(self) -> str:
        if not all(program.is_file() for program in self._programs()):
            self._install()
        for scope in SCOPES:
            older = self._older(self._entries(scope))
            if not older:
                continue
            command = self.system.platform.path_remove(older, scope)
            # The PATH of the machine belongs to the administrator.
            (self.system.run_privileged if scope == "Machine" else self.system.run)(command)
        listed = {_normal(entry) for scope in SCOPES for entry in self._entries(scope)}
        for folder in self._folders():
            if _normal(folder) not in listed:
                self.system.run(self.system.platform.path_add(str(folder)))
        for link, target in self._missing_shortcuts():
            link.parent.mkdir(parents=True, exist_ok=True)
            self.system.run(self.system.platform.shortcut_create(str(link), str(target)))
        return f"installed {self.app}@{self.spec.version}, open a new terminal to use it"

    def _missing_shortcuts(self) -> list:
        """The shortcuts that do not exist or still open another version."""
        missing = []
        for name, program in self.spec.shortcuts.items():
            link, target = self.menu / f"{name}.lnk", self.dest / program
            _, output = self.system.query(self.system.platform.shortcut_query(str(link)))
            if not link.is_file() or _normal(output.strip()) != _normal(target):
                missing.append((link, target))
        return missing

    def _programs(self) -> list:
        return [self.dest / name for name in self.spec.bin] if self.spec.unpack else [self.dest]

    def _folders(self) -> list:
        return list(dict.fromkeys(program.parent for program in self._programs()))

    def _root(self) -> Path:
        """The folder that holds every version of the tool."""
        parts = Path(self.spec.dest).parts
        position = next(i for i, part in enumerate(parts) if "{version}" in part)
        return Path(*self.dest.parts[: len(self.dest.parts) - len(parts) + position])

    def _older(self, entries: list) -> list:
        root = _normal(self._root()) + os.sep
        wanted = {_normal(folder) for folder in self._folders()}
        return [entry for entry in entries if _normal(entry).startswith(root) and _normal(entry) not in wanted]

    def _entries(self, scope: str) -> list:
        _, output = self.system.query(self.system.platform.path_query(scope))
        return [entry for entry in output.strip().split(";") if entry]

    def _install(self) -> None:
        url = self.spec.url.replace("{version}", self.spec.version)
        protected = "Program Files" in self.dest.parts
        if protected:
            work = Path(tempfile.mkdtemp())
        else:
            work = self.dest.parent / f".{self.dest.name}.download"
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
        try:
            archive = work / "archive"
            fetch(self.system, self.app, url, self.spec.sha256, archive)
            if not self.spec.unpack:
                self._place(archive, protected)
                return
            tree = work / "tree"
            if url.endswith(".msi"):
                tree = self._extract_msi(archive, tree)
            elif url.endswith(".7z"):
                tree.mkdir()
                self.system.run(self.system.platform.extract_7z(str(archive), str(tree)))
            else:
                _extract(url, archive, tree)
            top = list(tree.iterdir())
            if self.spec.strip and not url.endswith(".msi"):
                if len(top) != 1 or not top[0].is_dir():
                    raise ConfigError(f"{self.app}: strip needs an archive with one top folder")
                tree = top[0]
            if self.dest.exists():
                raise ConfigError(f"{self.app}: {self.dest} exists but lacks {list(self.spec.bin)}, remove it first")
            self._place(tree, protected)
        finally:
            shutil.rmtree(work, ignore_errors=True)

    def _extract_msi(self, archive: Path, tree: Path) -> Path:
        """The folder of the programs, which an msi keeps a few levels down."""
        package = archive.replace(archive.with_suffix(".msi"))
        self.system.run(self.system.platform.extract_msi(str(package), str(tree)))
        program = Path(self.spec.bin[0])
        found = next(tree.rglob(program.name), None)
        if found is None:
            raise ConfigError(f"{self.app}: the msi has no {program}")
        return found.parents[len(program.parts) - 1]

    def _place(self, found: Path, protected: bool) -> None:
        if not protected:
            found.replace(self.dest)
            return
        writable = [str(self.dest / folder) for folder in self.spec.writable]
        self.system.run_privileged(self.system.platform.tree_copy(str(found), str(self.dest), writable))


def fetch(system: System, app: str, url: str, sha256: str, dest: Path) -> None:
    """Downloads a file and stops when it is not the one the catalog expects."""
    system.download(url, dest)
    with dest.open("rb") as file:
        found = hashlib.file_digest(file, "sha256").hexdigest()
    if found != sha256:
        dest.unlink()
        raise ConfigError(f"{app}: the sha256 of {url} is {found}, the catalog expects {sha256}")


def _extract(url: str, archive: Path, tree: Path) -> None:
    if url.endswith(".zip"):
        with zipfile.ZipFile(archive) as file:
            file.extractall(tree)
    else:
        with tarfile.open(archive) as file:
            file.extractall(tree, filter="data")


def _normal(path: object) -> str:
    return os.path.normcase(os.path.normpath(str(path)))
