#!/usr/bin/env python3

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from engine.build.iso import build_iso
from engine.globals.paths import Paths
from engine.kickstart.render import FINISH_VALUES, KickstartOptions
from engine.media.netinst import ensure_netinst

RELEASE = "44"
NAME_GENERIC = "fedora"


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build an installer ISO that installs Fedora and then applies a host.")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("fetch", help="download the Fedora netinst ISO and check it")

    build = commands.add_parser("build", help="add the kickstart and your working tree to the netinst ISO")
    build.add_argument("--host", help="folder under host/ or docs/samples/ to apply, default: the machine asks on its first boot")
    build.add_argument("--out", type=Path, help="where to write the ISO, default: the cache folder")
    build.add_argument("--finish", choices=FINISH_VALUES, default="reboot", help="what the machine does after the first boot work")
    build.add_argument("--unattended", action="store_true", help="answer everything and wipe the disk, only for a throwaway machine")
    return parser.parse_args(argv)


def command_build(args: argparse.Namespace, paths: Paths) -> int:
    folders = (paths.repo / "host", paths.repo / "docs" / "samples")
    if args.host and not any((folder / args.host / "manifest.yml").is_file() for folder in folders):
        print(f"host '{args.host}' does not exist under host/ or docs/samples/")
        return 2
    source = ensure_netinst(paths.cache, RELEASE)
    name = f"{args.host or NAME_GENERIC}-{'unattended' if args.unattended else 'installer'}.iso"
    dest = args.out or paths.cache / name
    options = KickstartOptions(host=args.host or "", finish=args.finish, unattended=args.unattended)
    build_iso(paths.cache / "work", paths.repo, paths.files, source, dest, options)
    print(dest)
    if args.unattended:
        print("this ISO wipes the first disk it finds without asking, never put it on a USB for a real machine")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    paths = Paths.discover()
    if args.command == "fetch":
        print(ensure_netinst(paths.cache, RELEASE))
        return 0
    return command_build(args, paths)


if __name__ == "__main__":
    sys.exit(main())
