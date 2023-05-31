from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.config.catalog import DownloadSpec
from engine.globals.paths import Paths
from engine.resources.base import Check, Resource, State
from engine.system.shell import System


def resolve_dest(paths: Paths, spec: DownloadSpec) -> Path:
    return paths.expand_home(spec.dest.replace("{version}", spec.version))


@dataclass
class DownloadResource(Resource):
    """A single file fetched from a URL, it counts as installed when the file exists."""

    phase: ClassVar[str] = "downloads"
    app: str
    spec: DownloadSpec
    paths: Paths
    system: System

    @property
    def dest(self) -> Path:
        return resolve_dest(self.paths, self.spec)

    @property
    def url(self) -> str:
        return self.spec.url.replace("{version}", self.spec.version)

    def label(self) -> str:
        return f"{self.app}@{self.spec.version} in {self.dest}"

    def check(self) -> Check:
        return Check(State.OK if self.dest.exists() else State.NEW)

    @property
    def member(self) -> str:
        return self.spec.extract.replace("{version}", self.spec.version)

    @property
    def folder_work(self) -> Path:
        return self.dest.parent / f".{self.dest.name}.download"

    def apply(self) -> str:
        if self.spec.unpack:
            self._unpack()
            return f"unpacked {self.app}@{self.spec.version}"
        if self.spec.extract is None:
            self._fetch(self.dest)
        else:
            self._extract()
        command = self.system.platform.mode_command(self.spec.mode, str(self.dest))
        if command:
            self.system.run(command)
        return f"downloaded {self.app}@{self.spec.version}"

    def _fetch(self, destination: Path) -> None:
        self.system.run(["curl", "--fail", "--silent", "--show-error", "--location", "--create-dirs", "--output", str(destination), self.url])

    def _unpack(self) -> None:
        archive = self.folder_work / "archive"
        tree = self.folder_work / "tree"
        self._fetch(archive)
        self.system.run(["mkdir", "-p", str(tree)])
        if self.url.endswith(".zip"):
            self._unzip(archive, tree)
        else:
            self.system.run(["tar", "--extract", "--file", str(archive), "--directory", str(tree), f"--strip-components={self.spec.strip}"])
            self.system.run(["mv", str(tree), str(self.dest)])
        self.system.run(["rm", "-rf", str(self.folder_work)])

    def _unzip(self, archive: Path, tree: Path) -> None:
        """tar cannot read a zip and unzip has no strip, so a single top folder is moved out by hand, strip is 0 or 1."""
        self.system.run(["unzip", "-q", str(archive), "-d", str(tree)])
        if self.spec.strip == 0:
            self.system.run(["mv", str(tree), str(self.dest)])
        else:
            self.system.run(["sh", "-c", f'mv "{tree}"/*/ "{self.dest}"'])

    def _extract(self) -> None:
        archive = self.folder_work / "archive"
        self._fetch(archive)
        self.system.run(["tar", "--extract", "--file", str(archive), "--directory", str(self.folder_work), self.member])
        self.system.run(["mv", "-f", str(self.folder_work / self.member), str(self.dest)])
        self.system.run(["rm", "-rf", str(self.folder_work)])
