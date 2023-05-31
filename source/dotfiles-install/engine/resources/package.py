from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Optional, Sequence

from engine.config.catalog import FallbackSpec
from engine.globals.errors import CommandError, PackagesFailed
from engine.system.manager import PackageManager
from engine.resources.base import Check, Resource, State


@dataclass
class PackageResource(Resource):
    phase: ClassVar[str] = "packages"
    name: str
    manager: PackageManager
    url: Optional[str] = None
    weak_deps: bool = True
    listed_as: Optional[str] = None
    creates: Optional[Path] = None
    override: Optional[str] = None
    close: Optional[str] = None
    fallback: Optional[FallbackSpec] = None

    def label(self) -> str:
        return self.name

    def target(self) -> str:
        if self.url is None:
            return self.name
        return self.url.replace("{releasever}", self.manager.release_version())

    def check(self) -> Check:
        if self.creates and self.creates.exists():
            return Check(State.OK)
        return Check(State.OK if self.manager.is_installed(self.name, self.listed_as) else State.NEW)

    def apply(self) -> str:
        return self.apply_all([self])[0]

    @classmethod
    def batches(cls, resources: Sequence["PackageResource"]) -> list:
        return [list(resources)]

    @classmethod
    def apply_all(cls, resources: Sequence["PackageResource"]) -> list:
        if not resources:
            return []
        manager = resources[0].manager
        failed = {}
        for weak_deps in (True, False):
            group = [r.target() for r in resources if r.weak_deps is weak_deps and r.override is None]
            if not group:
                continue
            try:
                manager.install(group, weak_deps)
            except PackagesFailed as error:
                failed.update(error.failed)
        for resource in resources:
            if resource.override is None:
                continue
            try:
                manager.install_override(resource.target(), resource.override)
            except CommandError as error:
                failed[resource.target()] = error.code
        for resource in resources:
            if resource.fallback is None or resource.target() not in failed:
                continue
            try:
                manager.install_vendor(resource.fallback.url, resource.fallback.publisher, resource.fallback.args)
                del failed[resource.target()]
            except CommandError as error:
                print(f"{resource.name}: {error}")
        for resource in resources:
            if resource.close:
                manager.close(resource.close)
        if failed:
            raise PackagesFailed(failed)
        return [f"installed {resource.name}" for resource in resources]
