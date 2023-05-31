from dataclasses import dataclass
from pathlib import Path

from core import paths


@dataclass(frozen=True)
class Paths:
    repo: Path

    @property
    def cache(self) -> Path:
        return paths.cache(self.repo, "image") / "linux"

    @classmethod
    def discover(cls) -> "Paths":
        return cls(repo=paths.REPO)

    @property
    def files(self) -> Path:
        return paths.module(self.repo, "image") / "files"
