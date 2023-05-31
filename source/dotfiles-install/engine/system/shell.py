import getpass
import shlex
import shutil
import subprocess
import urllib.request
from pathlib import Path
from typing import Callable, Optional, Sequence

from engine.globals.errors import CommandError
from engine.system.platform import Platform

COMMAND_NOT_FOUND = 127


class System:
    """Every contact with the machine goes through here, so dry runs and tests have one seam."""

    def __init__(self, platform: Platform, dry_run: bool = False, out: Callable[[str], None] = print):
        self.platform = platform
        self.dry_run = dry_run
        self._out = out

    def is_root(self) -> bool:
        return self.platform.is_admin()

    def user(self) -> str:
        return getpass.getuser()

    def which(self, name: str) -> Optional[str]:
        return shutil.which(name)

    def query(self, command: Sequence[str]) -> tuple[int, str]:
        """Runs a read-only command, even during a dry run."""
        try:
            result = subprocess.run(
                self._resolve(command), stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", check=False
            )
        except FileNotFoundError:
            return COMMAND_NOT_FOUND, ""
        return result.returncode, result.stdout

    def run(self, command: Sequence[str], cwd: Optional[Path] = None, ok_codes: Sequence[int] = ()) -> None:
        if self.dry_run:
            self._out(f"+ {shlex.join(command)}")
            return
        result = subprocess.run(self._resolve(command), cwd=cwd, check=False)
        # Windows reports its codes as unsigned or signed numbers of 32 bits.
        if result.returncode != 0 and result.returncode & 0xFFFFFFFF not in ok_codes:
            raise CommandError(f"'{shlex.join(command)}' exited with {result.returncode}", result.returncode & 0xFFFFFFFF)

    def _resolve(self, command: Sequence[str]) -> list:
        """Windows only finds a bare name when it is an .exe, not a .cmd like npm."""
        return [shutil.which(command[0]) or command[0], *command[1:]]

    def download(self, url: str, dest: Path) -> None:
        try:
            urllib.request.urlretrieve(url, dest)
        except OSError as error:
            raise CommandError(f"cannot download {url}: {error}") from error

    def run_privileged(self, command: Sequence[str], cwd: Optional[Path] = None, ok_codes: Sequence[int] = ()) -> None:
        self.run(list(command) if self.is_root() else self.platform.elevate(command), cwd=cwd, ok_codes=ok_codes)
