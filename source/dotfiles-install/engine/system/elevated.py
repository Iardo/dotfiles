"""One administrator process for the whole run, so Windows asks for the rights once."""

import os
import secrets
import subprocess
import sys
import tempfile
import threading
from multiprocessing.connection import Listener
from pathlib import Path
from typing import Callable, Optional, Sequence

from engine.globals.errors import CommandError

BROKER = Path(__file__).with_name("broker.py")
SECONDS_POLL = 0.2


class ElevatedRunner:
    def __init__(self, elevate: Callable[[Sequence[str]], list]):
        self._elevate = elevate
        self._connection = None

    def run(self, command: Sequence[str], cwd: Optional[str] = None) -> int:
        if self._connection is None:
            self._connection = self._start()
        try:
            self._connection.send((list(command), cwd))
            return self._connection.recv()
        except (EOFError, OSError) as error:
            self._connection = None
            raise CommandError("the administrator window was closed") from error

    def _start(self):
        key = secrets.token_bytes(32)
        handle, key_file = tempfile.mkstemp(prefix="dotfiles-key-")
        with os.fdopen(handle, "wb") as file:
            file.write(key)
        try:
            with Listener(("127.0.0.1", 0), authkey=key) as listener:
                port = str(listener.address[1])
                process = subprocess.Popen(self._elevate([sys.executable, "-I", str(BROKER), port, key_file]))
                accepted: list = []
                thread = threading.Thread(target=lambda: accepted.append(listener.accept()), daemon=True)
                thread.start()
                while thread.is_alive():
                    if process.poll() is not None:
                        raise CommandError("the administrator permission was not given")
                    thread.join(SECONDS_POLL)
            if not accepted:
                raise CommandError("the administrator process did not connect")
            return accepted[0]
        finally:
            os.unlink(key_file)
