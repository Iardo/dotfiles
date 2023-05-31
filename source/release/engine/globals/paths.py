from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    repo: Path

    @classmethod
    def discover(cls) -> "Paths":
        return cls(repo=Path(__file__).resolve().parents[4])

    @property
    def changelog(self) -> Path:
        return self.repo / "changelog.md"

    @property
    def image_main(self) -> Path:
        return self.repo / "source" / "image" / "main.py"

    @property
    def iso(self) -> Path:
        return self.repo / ".cache" / "image" / "fedora-installer.iso"

    @property
    def version(self) -> Path:
        return self.repo / "version"
