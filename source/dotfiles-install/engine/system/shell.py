import getpass
import os
import shlex
import shutil
import ssl
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, Optional, Sequence

from engine.globals.errors import CommandError
from engine.system.elevated import ElevatedRunner
from engine.system.platform import Platform

COMMAND_NOT_FOUND = 127
# Some sites refuse the name Python gives itself.
AGENT_DOWNLOAD = "dotfiles-installer"


class System:
    """Every contact with the machine goes through here, so dry runs and tests have one seam."""

    def __init__(self, platform: Platform, dry_run: bool = False, out: Callable[[str], None] = print):
        self.platform = platform
        self.dry_run = dry_run
        self._out = out
        self._elevated = ElevatedRunner(platform.elevate)

    def refresh_path(self) -> None:
        """What a phase installed reaches the PATH of the system, not the one this process started with."""
        if self.platform.name != "win" or self.dry_run:
            return
        entries = [entry for entry in os.environ["PATH"].split(os.pathsep) if entry]
        for scope in ("Machine", "User"):
            _, output = self.query(self.platform.path_query(scope))
            entries += [entry for entry in output.strip().split(";") if entry and entry not in entries]
        os.environ["PATH"] = os.pathsep.join(entries)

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
        request = urllib.request.Request(url, headers={"User-Agent": AGENT_DOWNLOAD})
        try:
            with urllib.request.urlopen(request) as response, open(dest, "wb") as file:
                shutil.copyfileobj(response, file)
        except OSError as error:
            uncertified = isinstance(error, urllib.error.URLError) and isinstance(error.reason, ssl.SSLCertVerificationError)
            fallback = self.platform.download_fallback(url, str(dest), AGENT_DOWNLOAD)
            if uncertified and fallback:
                self.run(fallback)
                return
            raise CommandError(f"cannot download {url}: {error}") from error

    def run_privileged(self, command: Sequence[str], cwd: Optional[Path] = None, ok_codes: Sequence[int] = ()) -> None:
        if self.is_root():
            self.run(command, cwd=cwd, ok_codes=ok_codes)
        elif self.platform.one_prompt and not self.dry_run:
            self._run_elevated(command, cwd, ok_codes)
        else:
            self.run(self.platform.elevate(command), cwd=cwd, ok_codes=ok_codes)

    def _run_elevated(self, command: Sequence[str], cwd: Optional[Path], ok_codes: Sequence[int]) -> None:
        code = self._elevated.run(command, str(cwd) if cwd else None)
        if code != 0 and code & 0xFFFFFFFF not in ok_codes:
            raise CommandError(f"'{shlex.join(command)}' exited with {code}", code & 0xFFFFFFFF)
