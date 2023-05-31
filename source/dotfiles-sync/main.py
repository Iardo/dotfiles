#!/usr/bin/env python3

import argparse
import sys
from typing import Optional, Sequence

from engine.globals.config import PROFILES
from engine.globals.paths import Paths
from engine.sync.plan import apply_action, is_included, plan_repo
from engine.sync.repos import find_repos

EXIT_CHANGES = 1
EXIT_OK = 0


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Keep a folder synced with the VPS linked from every project under works.")
    parser.add_argument("profile", choices=sorted(PROFILES), help="what is synced, each profile has its own folder and links")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan", help="show what is missing, exit 1 when something is")
    commands.add_parser("apply", help="create the folders and the links, and move the files a project already has")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    profile = PROFILES[args.profile]
    paths = Paths.discover(profile)
    if not paths.sync.is_dir():
        print(f"{paths.sync} does not exist, create the folder and its mutagen session first")
        return EXIT_CHANGES

    repos = [repo for repo in find_repos(paths.works, profile.skipped, profile.skipped_names) if is_included(paths, profile, repo)]
    actions = [action for repo in repos for action in plan_repo(paths, profile, repo)]
    pending = [action for action in actions if action.kind != "conflict"]
    conflicts = [action for action in actions if action.kind == "conflict"]

    if args.command == "apply":
        for action in pending:
            apply_action(action)
            print(f"done -> {action.path}")
        for action in conflicts:
            print(action.label())
        summary = f"{len(repos)} projects, {len(pending)} applied, {len(conflicts)} conflicts"
        remaining = len(conflicts)
    else:
        for action in actions:
            print(action.label())
        summary = f"{len(repos)} projects, {len(pending)} changes, {len(conflicts)} conflicts"
        remaining = len(actions)

    if actions:
        print("-" * len(summary))
    print(summary)
    return EXIT_OK if not remaining else EXIT_CHANGES


if __name__ == "__main__":
    sys.exit(main())
