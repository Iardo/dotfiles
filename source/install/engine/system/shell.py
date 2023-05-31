import getpass
import os
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Callable, Optional, Sequence

from engine.globals.errors import CommandError

COMMAND_NOT_FOUND = 127


class System:
    """Every contact with the machine goes through here, so dry runs and tests have one seam."""

    def __init__(self, dry_run: bool = False, out: Callable[[str], None] = print):
        self.dry_run = dry_run
        self._out = out

    def is_root(self) -> bool:
        return os.geteuid() == 0

    def user(self) -> str:
        return getpass.getuser()

    def which(self, name: str) -> Optional[str]:
        return shutil.which(name)

    def query(self, command: Sequence[str]) -> tuple[int, str]:
        """Runs a read-only command, even during a dry run."""
        try:
            result = subprocess.run(list(command), capture_output=True, text=True, check=False)
        except FileNotFoundError:
            return COMMAND_NOT_FOUND, ""
        return result.returncode, result.stdout

    def run(self, command: Sequence[str], cwd: Optional[Path] = None) -> None:
        if self.dry_run:
            self._out(f"+ {shlex.join(command)}")
            return
        result = subprocess.run(list(command), cwd=cwd, check=False)
        if result.returncode != 0:
            raise CommandError(f"'{shlex.join(command)}' exited with {result.returncode}")

    def run_privileged(self, command: Sequence[str], cwd: Optional[Path] = None) -> None:
        prefix = [] if self.is_root() else ["sudo"]
        self.run([*prefix, *command], cwd=cwd)
