from dataclasses import dataclass
from typing import ClassVar, Optional, Sequence

from engine.system.manager import PackageManager
from engine.resources.base import Check, Resource, State


@dataclass
class PackageResource(Resource):
    phase: ClassVar[str] = "packages"
    name: str
    manager: PackageManager
    url: Optional[str] = None
    weak_deps: bool = True

    def label(self) -> str:
        return self.name

    def target(self) -> str:
        if self.url is None:
            return self.name
        return self.url.replace("{releasever}", self.manager.release_version())

    def check(self) -> Check:
        return Check(State.OK if self.manager.is_installed(self.name) else State.NEW)

    def apply(self) -> str:
        self.manager.install([self.target()], self.weak_deps)
        return f"installed {self.name}"

    @classmethod
    def apply_all(cls, resources: Sequence["PackageResource"]) -> list:
        if not resources:
            return []
        for weak_deps in (True, False):
            group = [resource for resource in resources if resource.weak_deps is weak_deps]
            if group:
                resources[0].manager.install([resource.target() for resource in group], weak_deps)
        return [f"installed {resource.name}" for resource in resources]
