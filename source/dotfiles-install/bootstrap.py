#!/usr/bin/env python3
"""Takes a fresh Fedora, macOS or Windows from nothing to the host manifest, it only needs Python, and sudo outside Windows.

    curl -fsSL https://raw.githubusercontent.com/Iardo/dotfiles/main/source/dotfiles-install/bootstrap.py | python3 - --host iardo-desktop-game-gnu
"""

import argparse
import importlib.util
import os
import shlex
import shutil
import stat
import subprocess
import sys
import time
from configparser import ConfigParser
from pathlib import Path
from typing import Optional, Sequence

URL_REPO = "https://github.com/Iardo/dotfiles.git"
PACKAGES = ("git", "python3-pyyaml")
# Where the repo stays, a downloaded folder is moved here and the script piped from the internet clones here.
DEST = "~/works/iardo/software/gitrepo/dotfiles"
EXIT_ERROR = 2
# The .bat closes its window on this one, the setup goes on in the new window.
EXIT_MOVED = 100
FLAGS_CONSOLE_NEW = 0x00000010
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
    parser.add_argument("--dest", help=f"where the repo stays, {DEST} when not given")
    parser.add_argument("--local", help="use this folder as the repo, where it is")
    parser.add_argument("--skip-path-check", action="store_true", help="run from any folder, it is not moved")
    parser.add_argument("-y", "--yes", action="store_true", help="do not ask before installing or applying")
    return parser.parse_args(argv)


def own_folder(script: Optional[str]) -> Optional[str]:
    """The repo this script is part of, none when it was piped into Python."""
    if not script or not Path(script).is_file():
        return None
    root = Path(script).resolve().parents[2]
    return str(root) if (root / "source" / "dotfiles-install" / "main.py").is_file() else None


def misplaced_folder(args: argparse.Namespace) -> Optional[Path]:
    """The folder to use as the repo when it is not where the repo has to be."""
    if args.skip_path_check or not args.local:
        return None
    source = Path(args.local).expanduser().resolve()
    return None if source == Path(args.dest).expanduser().resolve() else source


def confirm_move(source: Path, dest: Path, yes: bool, ask=input) -> bool:
    print(f"The dotfiles are in {source}\nThey only run from {dest}, from anywhere else nothing is installed.")
    if yes:
        return True
    try:
        return ask("Move the folder there now? [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def move_repo(source: Path, dest: Path) -> None:
    if dest.exists():
        path_backup = dest.with_name(f"{dest.name}.bak-{time.strftime('%Y%m%d%H%M%S')}")
        dest.rename(path_backup)
        print(f"the folder that was in {dest} is now {path_backup}")
    # A copy and a removal, Windows does not rename a folder that a terminal is in.
    shutil.copytree(source, dest, symlinks=True)
    # Windows does not remove the read only files that git keeps.
    for path in source.rglob("*"):
        if not path.is_symlink():
            path.chmod(path.stat().st_mode | stat.S_IWRITE)
    shutil.rmtree(source, ignore_errors=True)
    print(f"moved {source} to {dest}")
    if source.exists():
        print(f"{source} could not be removed entirely, delete it by hand")


def command_window(args: argparse.Namespace, dest: Path) -> list:
    """`call` keeps cmd from dropping the quotes of a path with spaces."""
    bat = dest / "source" / "dotfiles-install" / "bootstrap.win.bat"
    command = ["cmd", "/c", "call", str(bat), args.host or "", "--dest", str(dest)]
    return [*command, "--yes"] if args.yes else command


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


def build_steps_macos(
    args: argparse.Namespace, brew_exists: bool, venv_exists: bool, repo_exists: bool
) -> list:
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


def build_steps_windows(
    args: argparse.Namespace, git: Optional[str], yaml_exists: bool, repo_exists: bool
) -> list:
    steps = []
    # Git is only for the clone, a downloaded folder gets it later as one more app of the host.
    if not git and not args.local and not repo_exists:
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


def refuses_admin() -> bool:
    """Windows goes on with the rights, its terminal cannot drop them and the first run may well have them."""
    return sys.platform != "win32" and os.geteuid() == 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    supported = "error: only Fedora, macOS and Windows are supported"
    if sys.platform not in ("linux", "darwin", "win32"):
        print(supported, file=sys.stderr)
        return EXIT_ERROR
    if sys.platform == "linux" and read_os_release().get("ID") != "fedora":
        print(supported, file=sys.stderr)
        return EXIT_ERROR
    if refuses_admin():
        print("error: run this as your own user, it asks for administrator rights when it needs them", file=sys.stderr)
        return EXIT_ERROR

    args.dest = args.dest or DEST
    own = own_folder(globals().get("__file__"))
    if own and not args.local:
        args.local = own
    source = misplaced_folder(args)
    if source:
        dest = Path(args.dest).expanduser().resolve()
        if not confirm_move(source, dest, args.yes):
            print(f"error: nothing was installed, move the folder to {dest} or pass --skip-path-check", file=sys.stderr)
            return EXIT_ERROR
        try:
            move_repo(source, dest)
        except OSError as error:
            print(f"error: the folder could not be moved, close what is using it and run this again: {error}", file=sys.stderr)
            return EXIT_ERROR
        args.local = str(dest)
        if sys.platform == "win32":
            subprocess.Popen(command_window(args, dest), cwd=dest, creationflags=FLAGS_CONSOLE_NEW)
            return EXIT_MOVED
    checkout = Path(args.local or args.dest).expanduser()
    repo_exists = (checkout / ".git").exists()
    git = shutil.which("git") or (GIT_WINDOWS if Path(GIT_WINDOWS).exists() else None)
    if sys.platform == "darwin":
        venv_exists = (Path(VENV_MACOS).expanduser() / "bin" / "python").exists()
        steps = build_steps_macos(args, Path(BREW).exists(), venv_exists, repo_exists)
    elif sys.platform == "win32":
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
