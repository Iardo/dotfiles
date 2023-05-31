from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    repo: Path

    @property
    def cache(self) -> Path:
        return self.repo / ".cache" / "emulator"

    @classmethod
    def discover(cls) -> "Paths":
        return cls(repo=Path(__file__).resolve().parents[4])

    @property
    def runs(self) -> Path:
        return self.cache / "runs"
