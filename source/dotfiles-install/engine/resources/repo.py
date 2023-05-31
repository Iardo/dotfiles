from dataclasses import dataclass
from typing import ClassVar

from engine.resources.base import Check, Resource, State
from engine.resources.etc import EtcFileResource
from engine.system.manager import PackageManager


@dataclass
class RepoFileResource(EtcFileResource):
    """A .repo file in /etc/yum.repos.d, the package manager imports its key on the first install."""

    phase: ClassVar[str] = "repos"


@dataclass
class ReleaseResource(Resource):
    """A repository that comes as a release package, installed from a URL."""

    phase: ClassVar[str] = "repos"
    name: str
    url: str
    manager: PackageManager

    def label(self) -> str:
        return self.name

    def check(self) -> Check:
        return Check(State.OK if self.manager.is_installed(self.name) else State.NEW)

    def apply(self) -> str:
        self.manager.install([self.url.replace("{releasever}", self.manager.release_version())])
        return f"installed {self.name}"
