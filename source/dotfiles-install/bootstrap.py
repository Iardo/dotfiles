#!/usr/bin/env python3
"""Takes a fresh Fedora from nothing to the host manifest, it only needs python3 and sudo.

    curl -fsSL https://raw.githubusercontent.com/Iardo/dotfiles/main/source/dotfiles-install/bootstrap.py | python3 - --host iardo-desktop-game-gnu
"""

import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Optional, Sequence

URL_REPO = "https://github.com/Iardo/dotfiles.git"
PACKAGES = ("git", "python3-pyyaml")
EXIT_ERROR = 2


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare a fresh machine and apply its host manifest.")
    parser.add_argument("--host", help="folder under host/, it is remembered for the next runs")
    parser.add_argument("--repo", default=URL_REPO, help="where to clone the dotfiles from")
    parser.add_argument("--dest", default="~/works/iardo/software/gitrepo/dotfiles", help="where the dotfiles are cloned to")
    parser.add_argument("--local", help="use this checkout instead of cloning one")
    parser.add_argument("-y", "--yes", action="store_true", help="do not ask before installing or applying")
    return parser.parse_args(argv)


def read_os_release(path: str = "/etc/os-release") -> dict:
    values = {}
    for line in Path(path).read_text().splitlines():
        key, _, value = line.partition("=")
        if key and value:
            values[key] = value.strip('"')
    return values


def missing_packages(installed: Sequence[str]) -> list:
    return [name for name in PACKAGES if name not in installed]


def build_steps(args: argparse.Namespace, missing: Sequence[str], repo_exists: bool) -> list:
    """The commands to run in order, nothing here touches the machine."""
    steps = []
    if missing:
        steps.append(["sudo", "dnf", "install", "-y", *missing])

    checkout = Path(args.local or args.dest).expanduser()
    if not args.local and not repo_exists:
        steps.append(["git", "clone", args.repo, str(checkout)])

    # A fresh account already has its own .bashrc and friends, they are kept as .bak files.
    command = [sys.executable, str(checkout / "source" / "dotfiles-install" / "main.py"), "apply", "--backup"]
    steps.append([*command, "--yes"] if args.yes else command)
    return steps


def installed_packages() -> list:
    result = subprocess.run(["rpm", "-q", "--qf", "%{NAME}\n", *PACKAGES], capture_output=True, text=True, check=False)
    return result.stdout.split()


def remember_host(host: str) -> None:
    marker = Path("~/.config/dotfiles/host").expanduser()
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(f"{host}\n")


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if read_os_release().get("ID") != "fedora":
        print("error: only Fedora is supported for now", file=sys.stderr)
        return EXIT_ERROR
    if os.geteuid() == 0:
        print("error: run this as your own user, it asks for sudo when it needs it", file=sys.stderr)
        return EXIT_ERROR

    checkout = Path(args.local or args.dest).expanduser()
    steps = build_steps(args, missing_packages(installed_packages()), (checkout / ".git").exists())

    if args.host:
        remember_host(args.host)
    for step in steps:
        print(f"+ {shlex.join(step)}")
        code = subprocess.run(step, check=False).returncode
        if code != 0:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
