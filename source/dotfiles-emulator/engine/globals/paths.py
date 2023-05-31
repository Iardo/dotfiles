from dataclasses import dataclass
from pathlib import Path

from core import paths


@dataclass(frozen=True)
class Paths:
    repo: Path

    @property
    def cache_linux(self) -> Path:
        return paths.cache(self.repo, "emulator") / "linux"

    @property
    def cache_windows(self) -> Path:
        return paths.cache(self.repo, "emulator") / "windows"

    @classmethod
    def discover(cls) -> "Paths":
        return cls(repo=paths.REPO)

    @property
    def runs(self) -> Path:
        return self.cache_linux / "runs"

    @property
    def runs_windows(self) -> Path:
        return self.cache_windows / "runs"
