from dataclasses import dataclass
from pathlib import Path

from core import paths


@dataclass(frozen=True)
class Paths:
    repo: Path

    @classmethod
    def discover(cls) -> "Paths":
        return cls(repo=paths.REPO)

    @property
    def changelog(self) -> Path:
        return self.repo / "CHANGELOG.md"

    @property
    def image_main(self) -> Path:
        return paths.module(self.repo, "image") / "main.py"

    @property
    def iso(self) -> Path:
        return paths.cache(self.repo, "image") / "linux" / "fedora-installer.iso"

    @property
    def version(self) -> Path:
        return self.repo / "version"
