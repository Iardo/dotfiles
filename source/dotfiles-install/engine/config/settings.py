"""What this machine remembers between runs, in an INI file of the user."""

from configparser import ConfigParser
from pathlib import Path
from typing import Optional

from engine.globals.paths import Paths

SECTION = "dotfiles"


def _load(paths: Paths) -> ConfigParser:
    parser = ConfigParser(interpolation=None)
    parser.read(paths.config_file, encoding="utf-8")
    return parser


def remembered_host(paths: Paths) -> Optional[str]:
    """Machines set up before the INI file have the host alone in a `host` file."""
    host = _load(paths).get(SECTION, "host", fallback=None)
    if host is None and paths.host_file_old.is_file():
        host = paths.host_file_old.read_text(encoding="utf-8").strip()
    return host or None


def remember(paths: Paths, host: Optional[str] = None) -> None:
    """The repo is always written, the shell functions read it, the host only when one is given."""
    parser = _load(paths)
    if not parser.has_section(SECTION):
        parser.add_section(SECTION)
    host = host or remembered_host(paths)
    if host:
        parser.set(SECTION, "host", host)
    parser.set(SECTION, "repo", paths.root.as_posix())

    paths.config_file.parent.mkdir(parents=True, exist_ok=True)
    with open(paths.config_file, "w", encoding="utf-8") as handle:
        parser.write(handle)
    paths.host_file_old.unlink(missing_ok=True)
