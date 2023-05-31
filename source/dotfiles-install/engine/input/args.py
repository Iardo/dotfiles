import argparse
from typing import Optional, Sequence

from engine.flow.phases import PHASE_BUILDERS


def _phase(name: str) -> str:
    """argparse `choices` rejects an empty list of phases before Python 3.12, and macOS ships 3.9."""
    if name not in PHASE_BUILDERS:
        raise argparse.ArgumentTypeError(f"invalid phase '{name}', choose from {', '.join(PHASE_BUILDERS)}")
    return name


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("phases", nargs="*", type=_phase, help=f"any of {', '.join(PHASE_BUILDERS)}, default: all")
    shared.add_argument("--host", help="folder under host/, default: the one for this platform")
    shared.add_argument("--app", action="append", default=[], help="only this app, can be repeated")
    shared.add_argument("-v", "--verbose", action="store_true", help="also list what is already in place")

    parser = argparse.ArgumentParser(prog="main.py", description="Bring this machine in line with its host manifest.")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("plan", parents=[shared], help="show what differs, exit 1 when something does")

    apply = commands.add_parser("apply", parents=[shared], help="make the machine match the manifest")
    apply.add_argument("--backup", action="store_true", help="move real files out of the way before linking")
    apply.add_argument("--dry-run", action="store_true", help="print the commands instead of running them")
    apply.add_argument("-y", "--yes", action="store_true", help="do not ask before applying")

    unlisted = commands.add_parser("unlisted", help="show the packages installed on the system that the host does not declare")
    unlisted.add_argument("--host", help="folder under host/, default: the one for this platform")

    hardware = commands.add_parser("hardware", help="show the firmware this machine's drivers can use that the host does not declare")
    hardware.add_argument("--host", help="folder under host/, default: the one for this platform")

    listing = commands.add_parser("list", help="list hosts or the entries of a catalog category")
    listing.add_argument("what", choices=("apps", "hw", "sys", "dev", "hosts"))
    return parser.parse_args(argv)
