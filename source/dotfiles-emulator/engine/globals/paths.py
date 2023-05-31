from dataclasses import dataclass
from pathlib import Path

from core import paths


@dataclass(frozen=True)
class Paths:
    repo: Path

    @property
    def cache(self) -> Path:
        return paths.cache(self.repo, "emulator")

    @classmethod
    def discover(cls) -> "Paths":
        return cls(repo=paths.REPO)

    @property
    def runs(self) -> Path:
        return self.cache / "runs"
