from dataclasses import dataclass
from pathlib import Path

from engine.globals.config import Profile


@dataclass(frozen=True)
class Paths:
    works: Path
    sync: Path

    @classmethod
    def discover(cls, profile: Profile) -> "Paths":
        home = Path.home()
        return cls(works=home / "works", sync=home / profile.folder)
