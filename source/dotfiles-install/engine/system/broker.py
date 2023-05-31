"""The administrator side of the installer on Windows, it runs what the installer sends until the installer ends."""

import shutil
import subprocess
import sys
from multiprocessing.connection import Client
from pathlib import Path

CODE_NOT_FOUND = 127


def main(port: str, key_file: str) -> None:
    # It only connects to the installer and never listens, so nothing can reach it while it has the rights.
    with Client(("127.0.0.1", int(port)), authkey=Path(key_file).read_bytes()) as connection:
        while True:
            try:
                command, cwd = connection.recv()
            except (EOFError, OSError):
                return
            try:
                code = subprocess.run([shutil.which(command[0]) or command[0], *command[1:]], cwd=cwd, check=False).returncode
            except OSError as error:
                print(error)
                code = CODE_NOT_FOUND
            connection.send(code)


if __name__ == "__main__":
    main(*sys.argv[1:])
