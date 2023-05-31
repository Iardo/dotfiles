from dataclasses import dataclass, field
from pathlib import Path

from core import paths


@dataclass(frozen=True)
class Paths:
    root: Path
    home: Path = field(default_factory=Path.home)
    system_etc: Path = Path("/etc")
    system_firmware: Path = Path("/usr/lib/firmware")

    @classmethod
    def discover(cls) -> "Paths":
        return cls(root=paths.REPO)

    @property
    def config_app(self) -> Path:
        return self.root / "config" / "app"

    @property
    def config_etc(self) -> Path:
        return self.root / "config" / "etc"

    @property
    def hosts(self) -> Path:
        return self.root / "host"

    @property
    def samples(self) -> Path:
        """Hosts that describe no real machine, like the one for tests."""
        return self.root / "docs" / "samples"

    def catalog_for(self, category: str) -> Path:
        return paths.module(self.root, "install") / "catalog" / category

    @property
    def catalog(self) -> Path:
        return self.catalog_for("app")

    @property
    def repos(self) -> Path:
        return paths.module(self.root, "install") / "repo"

    @property
    def yum_repos(self) -> Path:
        return self.system_etc / "yum.repos.d"

    @property
    def config_file(self) -> Path:
        return self.home / ".config" / "dotfiles" / "config.ini"

    @property
    def host_file_old(self) -> Path:
        return self.home / ".config" / "dotfiles" / "host"

    @property
    def local_bin(self) -> Path:
        return self.home / ".local" / "bin"

    @property
    def cache_source(self) -> Path:
        return self.home / ".cache" / "dotfiles" / "source"

    def expand_home(self, raw: str) -> Path:
        if raw == "~":
            return self.home
        if raw.startswith("~/"):
            return self.home / raw[2:]
        return Path(raw)
