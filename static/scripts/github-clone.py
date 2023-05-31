#!/usr/bin/env python3
"""
Clones every repository of the GitHub account that is not on the machine yet, what is there is not touched.
The forks go to their own folder.
The private ones are listed only signed in, with `gh auth login` or GITHUB_TOKEN. Without it the public ones
are cloned and it fails, so none is left out without saying.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ACCOUNT = "Iardo"
GITREPO = Path.home() / "works" / "iardo" / "software" / "gitrepo"
GITFORK = GITREPO.parent / "gitfork"
# The host of ~/.ssh/config that signs in with the key of this account.
HOST_SSH = "github.iardo"
PAGE = 100
MESSAGE_SIGN_IN = "the private repositories are not listed, sign in with `gh auth login` and run it again"


def warn_sign_in():
    """In red on a terminal, it is easy to miss among the output of the installer."""
    message = MESSAGE_SIGN_IN
    if sys.stderr.isatty() and "NO_COLOR" not in os.environ:
        # An empty command turns the colors on in the old console of Windows.
        if os.name == "nt":
            os.system("")
        message = f"\033[31m{message}\033[0m"
    print(message, file=sys.stderr)


def missing(secret: str) -> dict:
    """The folder each missing repository goes to, by its name."""
    return {name: folder for name, folder in repositories(secret).items() if not (folder / name).exists()}


def token() -> str:
    """Empty when not signed in."""
    if os.environ.get("GITHUB_TOKEN"):
        return os.environ["GITHUB_TOKEN"]
    program = shutil.which("gh")
    if not program and os.name == "nt":
        program = str(Path(os.environ["ProgramFiles"]) / "GitHub CLI" / "gh.exe")
    try:
        result = subprocess.run([program or "gh", "auth", "token"], capture_output=True, text=True)
    except OSError:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def repositories(secret: str) -> dict:
    """The folder of every repository, by its name."""
    url = "https://api.github.com/user/repos?affiliation=owner" if secret else f"https://api.github.com/users/{ACCOUNT}/repos?type=owner"
    headers = {"User-Agent": "github-clone", "Accept": "application/vnd.github+json"}
    if secret:
        headers["Authorization"] = f"Bearer {secret}"
    folders, page = {}, 1
    while True:
        request = urllib.request.Request(f"{url}&per_page={PAGE}&page={page}", headers=headers)
        with urllib.request.urlopen(request, timeout=30) as response:
            found = json.load(response)
        for repo in found:
            if repo["owner"]["login"] == ACCOUNT:
                folders[repo["name"]] = GITFORK if repo["fork"] else GITREPO
        if len(found) < PAGE:
            return dict(sorted(folders.items(), key=lambda item: item[0].lower()))
        page += 1


def ssh_program() -> str:
    """On Windows the ssh of the system, the one Git ships does not see its agent."""
    if os.name == "nt":
        return str(Path(os.environ["SystemRoot"]) / "System32" / "OpenSSH" / "ssh.exe")
    return "ssh"


def ssh_problem() -> str:
    """Empty when the key signs in as the account, else what ssh said."""
    command = [ssh_program(), "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", f"git@{HOST_SSH}"]
    try:
        # GitHub gives no shell, so it exits with an error even when the key is accepted.
        result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    except OSError as error:
        return str(error)
    return "" if f"Hi {ACCOUNT}!" in result.stderr else result.stderr.strip()


def git_program() -> str:
    """A terminal opened before Git was installed does not have it in the PATH yet."""
    found = shutil.which("git")
    if found or os.name != "nt":
        return found or "git"
    return str(Path(os.environ["ProgramFiles"]) / "Git" / "cmd" / "git.exe")


def clone(name: str, folder: Path) -> bool:
    environment = {**os.environ, "GIT_SSH": ssh_program()} if os.name == "nt" else None
    command = [git_program(), "clone", f"git@{HOST_SSH}:{ACCOUNT}/{name}.git", str(folder / name)]
    return subprocess.run(command, env=environment).returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "apply"), help="plan shows what is missing, apply clones it")
    args = parser.parse_args()

    try:
        secret = token()
        folders = missing(secret)
    except OSError as error:
        print(f"cannot list the repositories of {ACCOUNT}: {error}", file=sys.stderr)
        return 2

    if not folders:
        if not secret:
            warn_sign_in()
            return 1
        print(f"every repository of {ACCOUNT} is in {GITREPO} or, if it is a fork, in {GITFORK}")
        return 0
    if args.command == "plan":
        for name, folder in folders.items():
            print(f"would clone {name} in {folder}")
        if not secret:
            warn_sign_in()
        return 1

    problem = ssh_problem()
    if problem:
        print(
            f"\nnothing was cloned, ssh cannot sign in to {HOST_SSH} as {ACCOUNT}: {problem}\n"
            f"Put the keys and the config in ~/.ssh, check that `ssh -T git@{HOST_SSH}` greets you, "
            "and run `github-clone.py apply` or the installer again.\n",
            file=sys.stderr,
        )
        return 1

    for folder in set(folders.values()):
        folder.mkdir(parents=True, exist_ok=True)
    failed = [name for name, folder in folders.items() if not clone(name, folder)]
    if failed:
        print(f"could not clone {', '.join(failed)}", file=sys.stderr)
    if not secret:
        warn_sign_in()
    return 1 if failed or not secret else 0


if __name__ == "__main__":
    sys.exit(main())
