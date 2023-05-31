#!/usr/bin/env python3
"""Takes a fresh Fedora, macOS or Windows from nothing to the host manifest, it only needs Python, and sudo outside Windows.

    curl -fsSL https://raw.githubusercontent.com/Iardo/dotfiles/main/source/dotfiles-install/bootstrap.py | python3 - --host iardo-desktop-game-gnu
"""

import argparse
import importlib.util
import os
import shlex
import shutil
import subprocess
import sys
from configparser import ConfigParser
from pathlib import Path
from typing import Optional, Sequence

URL_REPO = "https://github.com/Iardo/dotfiles.git"
PACKAGES = ("git", "python3-pyyaml")
EXIT_ERROR = 2
BREW = "/opt/homebrew/bin/brew"
# A git that was just installed is not on the PATH of this process yet.
GIT_WINDOWS = r"C:\Program Files\Git\cmd\git.exe"
URL_BREW = "https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh"
# macOS has no PyYAML and Homebrew builds Python from source on old releases, so it goes in its own venv.
VENV_MACOS = "~/.local/share/dotfiles/venv"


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
    return steps + steps_apply(args, sys.executable, repo_exists)


def build_steps_macos(args: argparse.Namespace, brew_exists: bool, venv_exists: bool, repo_exists: bool) -> list:
    """Homebrew goes first, it also brings the command line tools that have git."""
    venv = Path(VENV_MACOS).expanduser()
    steps = []
    if not brew_exists:
        unattended = ["env", "NONINTERACTIVE=1"] if args.yes else []
        # With the script piped in, the installer cannot ask for the password, so sudo asks for it first.
        steps.append(["sudo", "-v"])
        steps.append([*unattended, "/bin/bash", "-c", f'/bin/bash -c "$(curl -fsSL {URL_BREW})"'])
    if not venv_exists:
        steps.append([sys.executable, "-m", "venv", str(venv)])
        steps.append([str(venv / "bin" / "pip"), "install", "pyyaml"])
    return steps + steps_apply(args, str(venv / "bin" / "python"), repo_exists)


def build_steps_windows(args: argparse.Namespace, git: Optional[str], yaml_exists: bool, repo_exists: bool) -> list:
    steps = []
    if not git:
        options = ["--source", "winget", "--accept-source-agreements", "--accept-package-agreements"]
        steps.append(["winget", "install", "--id", "Git.Git", "--exact", *options])
    if not yaml_exists:
        steps.append([sys.executable, "-m", "pip", "install", "--user", "pyyaml"])
    return steps + steps_apply(args, sys.executable, repo_exists, git or GIT_WINDOWS)


def steps_apply(args: argparse.Namespace, python: str, repo_exists: bool, git: str = "git") -> list:
    steps = []
    checkout = Path(args.local or args.dest).expanduser()
    if not args.local and not repo_exists:
        steps.append([git, "clone", args.repo, str(checkout)])

    # A fresh account already has its own .bashrc and friends, they are kept as .bak files.
    command = [python, str(checkout / "source" / "dotfiles-install" / "main.py"), "apply", "--backup"]
    steps.append([*command, "--yes"] if args.yes else command)
    return steps


def installed_packages() -> list:
    result = subprocess.run(["rpm", "-q", "--qf", "%{NAME}\n", *PACKAGES], capture_output=True, text=True, check=False)
    return result.stdout.split()


def remember(host: Optional[str], checkout: Path) -> None:
    """The same file `engine/config/settings.py` reads, written here because the repo may not be cloned yet."""
    path = Path("~/.config/dotfiles/config.ini").expanduser()
    parser = ConfigParser(interpolation=None)
    parser.read(path, encoding="utf-8")
    if not parser.has_section("dotfiles"):
        parser.add_section("dotfiles")
    if host:
        parser.set("dotfiles", "host", host)
    parser.set("dotfiles", "repo", checkout.resolve().as_posix())
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        parser.write(handle)


def is_admin() -> bool:
    if sys.platform == "win32":
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    return os.geteuid() == 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    supported = "error: only Fedora, macOS and Windows are supported"
    if sys.platform not in ("linux", "darwin", "win32"):
        print(supported, file=sys.stderr)
        return EXIT_ERROR
    if sys.platform == "linux" and read_os_release().get("ID") != "fedora":
        print(supported, file=sys.stderr)
        return EXIT_ERROR
    if is_admin():
        print("error: run this as your own user, it asks for administrator rights when it needs them", file=sys.stderr)
        return EXIT_ERROR

    checkout = Path(args.local or args.dest).expanduser()
    repo_exists = (checkout / ".git").exists()
    if sys.platform == "darwin":
        venv_exists = (Path(VENV_MACOS).expanduser() / "bin" / "python").exists()
        steps = build_steps_macos(args, Path(BREW).exists(), venv_exists, repo_exists)
    elif sys.platform == "win32":
        git = shutil.which("git") or (GIT_WINDOWS if Path(GIT_WINDOWS).exists() else None)
        steps = build_steps_windows(args, git, importlib.util.find_spec("yaml") is not None, repo_exists)
    else:
        steps = build_steps(args, missing_packages(installed_packages()), repo_exists)

    remember(args.host, checkout)
    for step in steps:
        print(f"+ {shlex.join(step)}")
        code = subprocess.run(step, check=False).returncode
        if code != 0:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
