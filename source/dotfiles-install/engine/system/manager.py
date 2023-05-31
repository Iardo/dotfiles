import os
import tempfile
import threading
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Sequence

from engine.globals.errors import CommandError, ConfigError, PackagesFailed
from engine.system.shell import System


class PackageManager(ABC):
    @abstractmethod
    def is_installed(self, name: str, listed_as: Optional[str] = None) -> bool:
        """listed_as is another name the system lists the package by, only winget needs it."""

    @abstractmethod
    def install(self, names: Sequence[str], weak_deps: bool = True) -> None:
        """With weak_deps off the packages the names only recommend are not installed."""

    def install_override(self, name: str, options: str) -> None:
        """Installs one package passing its installer other options."""
        raise ConfigError(f"only winget can override an installer, remove override from '{name}'")

    def install_vendor(self, url: str, publisher: str, args: Sequence[str]) -> None:
        """Installs from the site of who makes it, when the repository cannot."""
        raise ConfigError(f"only winget has a fallback, remove it from {url}")

    def close(self, process: str) -> None:
        """Closes an app its installer started."""
        raise ConfigError(f"only winget closes apps, remove close: {process}")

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

    def is_installed(self, name: str, listed_as: Optional[str] = None) -> bool:
        if listed_as:
            raise ConfigError(f"only winget has other names, remove listed_as from '{name}'")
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


class Brew(PackageManager):
    """Homebrew on Apple Silicon, it installs as the user and never with sudo."""

    def __init__(self, system: System):
        self._system = system

    def is_installed(self, name: str, listed_as: Optional[str] = None) -> bool:
        if listed_as:
            raise ConfigError(f"only winget has other names, remove listed_as from '{name}'")
        code, _ = self._system.query([BREW, "list", "--formula", "--versions", name])
        return code == 0

    def install(self, names: Sequence[str], weak_deps: bool = True) -> None:
        if not weak_deps:
            raise ConfigError(f"Homebrew has no weak dependencies to skip, remove weak_deps from {list(names)}")
        self._system.run([BREW, "install", *names])

    def release_version(self) -> str:
        _, output = self._system.query(["sw_vers", "-productVersion"])
        return output.strip()

    def owners(self, files: Sequence[str]) -> list:
        raise ConfigError("the firmware check only works on Linux")

    def user_installed(self) -> list:
        _, listing = self._system.query([BREW, "leaves", "--installed-on-request"])
        return sorted(set(listing.split()))


def _split_source(name: str) -> tuple:
    """The winget source of a package and its id in that source."""
    if name.startswith(PREFIX_MSSTORE):
        return "msstore", name[len(PREFIX_MSSTORE):]
    return "winget", name


class Winget(PackageManager):
    """
    Packages go by their exact winget id, the Microsoft Store ones are written as msstore/<id>.
    An installer that needs administrator rights asks for them itself.
    """

    def __init__(self, system: System):
        self._system = system
        self._listed: Optional[set] = None
        self._lock = threading.Lock()

    def is_installed(self, name: str, listed_as: Optional[str] = None) -> bool:
        """What was installed by other means has no winget id, so it is also searched by its listed name."""
        # winget fails with an internal error when it is asked several times at once.
        with self._lock:
            if _split_source(name)[1].lower() in self._listing():
                return True
            searches = [("--id", _split_source(name)[1])] + ([("--name", listed_as)] if listed_as else [])
            for option, value in searches:
                code, _ = self._system.query(["winget", "list", option, value, "--exact", "--accept-source-agreements"])
                if code == 0:
                    return True
            return False

    def listed(self, name: str) -> bool:
        """Only the whole list, without asking for the id by itself."""
        with self._lock:
            return _split_source(name)[1].lower() in self._listing()

    def _listing(self) -> set:
        """
        Every word of the whole list, asked once because each question to winget takes over a second.
        An id that is not in it is still asked for by itself.
        """
        if self._listed is None:
            _, output = self._system.query(["winget", "list", "--accept-source-agreements"])
            self._listed = set(output.lower().split())
        return self._listed

    def install(self, names: Sequence[str], weak_deps: bool = True) -> None:
        if not weak_deps:
            raise ConfigError(f"winget has no weak dependencies to skip, remove weak_deps from {list(names)}")
        if self._system.dry_run:
            for name in names:
                self._system.run(self._command(name))
            return
        self._listed = None
        # One permission for all of them, what refuses to run as administrator is tried again as the user.
        pending = self._install_elevated(names) if len(names) > 1 else list(names)
        failed = {}
        for name in pending:
            try:
                self._system.run(self._command(name), ok_codes=CODES_WINGET_DONE)
            except CommandError as error:
                if error.code not in CODES_WINGET_DOWNLOAD or not self._install_older(name):
                    failed[name] = error.code
        if failed:
            raise PackagesFailed(failed)

    def _install_older(self, name: str) -> bool:
        """
        A publisher that replaces or removes a file breaks the latest version of the repository until it is updated.
        An older one usually still downloads and is checked the same way, the app updates itself afterwards.
        """
        source, identifier = _split_source(name)
        _, output = self._system.query(["winget", "show", "--id", identifier, "--exact", "--source", source, "--versions", "--accept-source-agreements"])
        lines = [line.strip() for line in output.splitlines()]
        start = next((i for i, line in enumerate(lines) if line and set(line) == {"-"}), len(lines))
        # The first one is the latest, which just failed.
        for version in [line for line in lines[start + 1:] if line][1:1 + OLDER_VERSIONS]:
            try:
                self._system.run([*self._command(name), "--version", version], ok_codes=CODES_WINGET_DONE)
            except CommandError:
                continue
            print(f"{name}: the latest version did not download, installed {version}")
            return True
        return False

    def install_vendor(self, url: str, publisher: str, args: Sequence[str]) -> None:
        if self._system.dry_run:
            self._system.run(["download", url])
            return
        with tempfile.TemporaryDirectory(prefix="dotfiles-vendor-") as folder:
            program = Path(folder) / "setup.exe"
            self._system.download(url, program)
            # The file changes with every version, so who signed it is checked instead of its hash.
            _, output = self._system.query(self._system.platform.signer_query(str(program)))
            if output.strip() != publisher:
                raise CommandError(f"{url} is not signed by '{publisher}', it was not run")
            self._system.run([str(program), *args])

    def install_override(self, name: str, options: str) -> None:
        # As the user, for the installers that start their app unless told not to.
        self._listed = None
        self._system.run([*self._command(name), "--override", options], ok_codes=CODES_WINGET_DONE)

    def close(self, process: str) -> None:
        # With the rights, an app started by an elevated installer has them too.
        self._system.run_privileged(self._system.platform.close_app(process))

    def _command(self, name: str) -> list:
        source, identifier = _split_source(name)
        return ["winget", "install", "--id", identifier, "--exact", "--source", source, *OPTIONS_WINGET_INSTALL]

    def _install_elevated(self, names: Sequence[str]) -> list:
        """Installs in one elevated window and returns the names that did not finish there."""
        handle, results = tempfile.mkstemp(prefix="dotfiles-winget-", suffix=".txt")
        os.close(handle)
        packages = ", ".join("@('{}', '{}', '{}')".format(name, *_split_source(name)) for name in names)
        options = " ".join(OPTIONS_WINGET_INSTALL)
        log = results.replace("'", "''")
        script = (
            f"foreach ($p in @({packages})) {{ winget install --id $p[2] --exact --source $p[1] {options}; "
            f"Add-Content -LiteralPath '{log}' -Value ($p[0] + ' ' + $LASTEXITCODE) }}; exit 0"
        )
        try:
            self._system.run_privileged(["powershell", "-NoProfile", "-Command", script])
            rows = [line.split() for line in Path(results).read_text(errors="replace").splitlines()]
        finally:
            os.unlink(results)
        done = {name for name, code in rows if int(code) & 0xFFFFFFFF in (0, *CODES_WINGET_DONE)}
        return [name for name in names if name not in done]

    def release_version(self) -> str:
        _, output = self._system.query(["cmd", "/c", "ver"])
        return output.strip()

    def owners(self, files: Sequence[str]) -> list:
        raise ConfigError("the firmware check only works on Linux")

    def user_installed(self) -> list:
        """Empty, winget cannot tell what the user chose from what came with Windows."""
        return []


BREW = "/opt/homebrew/bin/brew"
OPTION_NO_WEAK_DEPS = "--setopt=install_weak_deps=False"
OPTIONS_WINGET_INSTALL = ("--accept-source-agreements", "--accept-package-agreements")
# Already installed twice, no newer version, and reboot required or started.
CODES_WINGET_DONE = (0x8A15010D, 0x8A150061, 0x8A15002B, 0x8A150109, 0x8A15010B)
# The download failed, or it is not the file the manifest expects.
CODES_WINGET_DOWNLOAD = (0x8A150008, 0x8A150011)
OLDER_VERSIONS = 2
SECONDS_INSTALLER = 3600
PREFIX_MSSTORE = "msstore/"
MANAGERS = {"fedora": Dnf, "macos": Brew, "windows": Winget}


def package_manager_for(distribution: str, system: System) -> PackageManager:
    if distribution not in MANAGERS:
        raise ConfigError(f"no package manager is known for distribution '{distribution}'")
    return MANAGERS[distribution](system)
