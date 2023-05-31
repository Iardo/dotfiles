#!/usr/bin/env python3

import argparse
import sys
from datetime import date
from typing import Optional, Sequence

from engine.globals.paths import Paths
from engine.notes import changelog
from engine.publish.flow import EXIT_ERROR, EXIT_OK, draft
from engine.publish.shell import CommandError, Shell
from engine.version import semver


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Version the repo and prepare a release with the installer ISO.")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("show", help="print the current version")

    bump = commands.add_parser("bump", help="raise the version and add its empty section to CHANGELOG.md")
    bump.add_argument("part", choices=semver.PARTS)

    draft_parser = commands.add_parser("draft", help="build the ISO and create a draft release on GitHub for the tag you pushed")
    draft_parser.add_argument("--dry-run", action="store_true", help="run the checks and print the commands without changing anything")
    draft_parser.add_argument("--yes", action="store_true", help="do not ask before creating the draft")
    return parser.parse_args(argv)


def command_bump(part: str, paths: Paths) -> int:
    version = semver.bump(semver.read(paths.version), part)
    paths.changelog.write_text(changelog.stub(paths.changelog.read_text(), str(version), date.today().isoformat()))
    semver.write(paths.version, version)
    print(f"{version}, write what changed under '## [{version}]' in CHANGELOG.md and commit both files")
    return EXIT_OK


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    paths = Paths.discover()
    try:
        if args.command == "show":
            print(semver.read(paths.version))
            return EXIT_OK
        if args.command == "bump":
            return command_bump(args.part, paths)
        return draft(Shell(paths.repo, args.dry_run), paths, args.yes)
    except (CommandError, ValueError) as error:
        print(error)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
