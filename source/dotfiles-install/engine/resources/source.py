from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.config.catalog import SourceSpec
from engine.globals.paths import Paths
from engine.resources.base import Check, Resource, State
from engine.system.manager import PackageManager
from engine.system.shell import System


def resolve_prefix(paths: Paths, spec: SourceSpec, version: str) -> Path:
    return paths.expand_home(spec.prefix.replace("{version}", version))


@dataclass
class SourceResource(Resource):
    """One version of an app built from a git checkout and installed under its own prefix."""

    phase: ClassVar[str] = "sources"
    app: str
    spec: SourceSpec
    version: str
    distribution: str
    paths: Paths
    system: System
    manager: PackageManager

    @property
    def prefix(self) -> Path:
        return resolve_prefix(self.paths, self.spec, self.version)

    @property
    def checkout(self) -> Path:
        return self.paths.cache_source / f"{self.app}-{self.version}"

    def label(self) -> str:
        return f"{self.app}@{self.version} in {self.prefix}"

    def check(self) -> Check:
        installed = (self.prefix / self.spec.creates).exists()
        return Check(State.OK if installed else State.NEW)

    def apply(self) -> str:
        self._install_build_dependencies()
        self._fetch()
        for command in self.spec.build:
            self.system.run(self._shell(command), cwd=self.checkout)
        privileged = not self.prefix.is_relative_to(self.paths.home)
        for command in self.spec.install:
            run = self.system.run_privileged if privileged else self.system.run
            run(self._shell(command), cwd=self.checkout)
        return f"built {self.app}@{self.version}"

    def _install_build_dependencies(self) -> None:
        names = self.spec.depends.get(self.distribution, ())
        missing = [name for name in names if not self.manager.is_installed(name)]
        if missing:
            self.manager.install(missing)

    def _fetch(self) -> None:
        if self.checkout.exists():
            return
        if not self.system.dry_run:
            self.paths.cache_source.mkdir(parents=True, exist_ok=True)
        folder = str(self.checkout)
        # Fetching one ref works for a tag, a branch and a full commit hash alike.
        self.system.run(["git", "init", "--quiet", folder])
        self.system.run(["git", "-C", folder, "remote", "add", "origin", self.spec.git])
        self.system.run(["git", "-C", folder, "fetch", "--quiet", "--depth", "1", "origin", self.spec.ref(self.version)])
        self.system.run(["git", "-C", folder, "checkout", "--quiet", "FETCH_HEAD"])

    def _shell(self, command: str) -> list:
        command = command.replace("{prefix}", str(self.prefix)).replace("{version}", self.version)
        return self.system.platform.shell_command(command)
