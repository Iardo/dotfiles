from abc import ABC, abstractmethod
from typing import Sequence

from engine.globals.errors import ConfigError
from engine.system.shell import System


class PackageManager(ABC):
    @abstractmethod
    def is_installed(self, name: str) -> bool: ...

    @abstractmethod
    def install(self, names: Sequence[str], weak_deps: bool = True) -> None:
        """With weak_deps off the packages the names only recommend are not installed."""

    @abstractmethod
    def release_version(self) -> str: ...

    @abstractmethod
    def owners(self, files: Sequence[str]) -> list:
        """The packages that own the given files."""

    @abstractmethod
    def user_installed(self) -> list:
        """Packages the user chose, without the ones that came with the system installer."""


class Dnf(PackageManager):
    def __init__(self, system: System):
        self._system = system

    def is_installed(self, name: str) -> bool:
        code, _ = self._system.query(["rpm", "-q", "--quiet", name])
        return code == 0

    def install(self, names: Sequence[str], weak_deps: bool = True) -> None:
        options = [] if weak_deps else [OPTION_NO_WEAK_DEPS]
        self._system.run_privileged(["dnf", "install", "-y", *options, *names])

    def release_version(self) -> str:
        _, output = self._system.query(["rpm", "-E", "%fedora"])
        return output.strip()

    def owners(self, files: Sequence[str]) -> list:
        names = set()
        for start in range(0, len(files), 400):
            _, output = self._system.query(["rpm", "-qf", "--qf", "%{NAME}\n", *files[start:start + 400]])
            names.update(line for line in output.split() if line)
        return sorted(names)

    def user_installed(self) -> list:
        _, listing = self._system.query(["dnf", "repoquery", "--userinstalled", "-q", "--qf", "%{name}\n"])
        names = sorted(set(listing.split()))
        if not names:
            return []
        # The installer puts everything in within the first hour after `filesystem`.
        _, first = self._system.query(["rpm", "-q", "--qf", "%{INSTALLTIME}", "filesystem"])
        cutoff = int(first) + SECONDS_INSTALLER
        _, rows = self._system.query(["rpm", "-q", "--qf", "%{NAME}\t%{INSTALLTIME}\n", *names])
        pairs = [row.split("\t") for row in rows.splitlines() if "\t" in row]
        return sorted({name for name, when in pairs if int(when) > cutoff})


OPTION_NO_WEAK_DEPS = "--setopt=install_weak_deps=False"
SECONDS_INSTALLER = 3600
MANAGERS = {"fedora": Dnf}


def package_manager_for(distribution: str, system: System) -> PackageManager:
    if distribution not in MANAGERS:
        raise ConfigError(f"no package manager is known for distribution '{distribution}'")
    return MANAGERS[distribution](system)
