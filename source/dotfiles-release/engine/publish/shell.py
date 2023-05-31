import subprocess
from pathlib import Path


class CommandError(Exception):
    pass


class Shell:
    """The only place that runs commands, `read` only looks and always runs, `write` changes things and obeys the dry run."""

    def __init__(self, folder: Path, dry_run: bool = False):
        self.folder = folder
        self.dry_run = dry_run

    def read(self, command: list) -> str:
        try:
            done = subprocess.run(command, cwd=self.folder, capture_output=True, text=True)
        except OSError as error:
            raise CommandError(f"{command[0]}: {error.strerror}") from error
        if done.returncode != 0:
            raise CommandError(f"{' '.join(command)}: {done.stderr.strip()}")
        return done.stdout.strip()

    def write(self, command: list) -> None:
        print(f"+ {' '.join(command)}")
        if self.dry_run:
            return
        if subprocess.run(command, cwd=self.folder).returncode != 0:
            raise CommandError(f"failed: {' '.join(command)}")
