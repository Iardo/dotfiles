import sys
from typing import Callable

from engine.globals.paths import Paths
from engine.notes import changelog
from engine.publish.shell import CommandError, Shell
from engine.version import semver

BRANCH = "main"
EXIT_ERROR = 1
EXIT_OK = 0
REMOTE = "origin"
REPO = "Iardo/dotfiles"


def find_problems(shell: Shell, paths: Paths, version: str) -> list:
    problems = []
    tag = f"v{version}"
    tag_object = ""

    if shell.read(["git", "status", "--porcelain"]):
        problems.append("the working tree has changes, commit them first because the ISO is built from it")
    if shell.read(["git", "rev-parse", "--abbrev-ref", "HEAD"]) != BRANCH:
        problems.append(f"the branch is not {BRANCH}")

    try:
        if shell.read(["git", "rev-list", "--count", "@{upstream}..HEAD"]) != "0":
            problems.append("there are commits that are not pushed, push them first")
    except CommandError:
        problems.append(f"{BRANCH} has no upstream, push it first")

    try:
        tag_object = shell.read(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}"])
    except CommandError:
        problems.append(f"the tag {tag} does not exist, create it with: git tag -a {tag} -m {tag}")

    if tag_object:
        if shell.read(["git", "rev-parse", f"{tag}^{{commit}}"]) != shell.read(["git", "rev-parse", "HEAD"]):
            problems.append(f"the tag {tag} does not point at the current commit")
        try:
            remote = shell.read(["git", "ls-remote", "--tags", REMOTE, f"refs/tags/{tag}"])
        except CommandError as error:
            problems.append(f"cannot read {REMOTE}: {error}")
        else:
            if remote.split()[:1] != [tag_object]:
                problems.append(f"the tag {tag} is not pushed to {REMOTE}, push it with: git push {REMOTE} {tag}")

    if changelog.section(paths.changelog.read_text(), version) is None:
        problems.append(f"CHANGELOG.md has no text under '## [{version}]'")

    try:
        shell.read(["gh", "auth", "status"])
    except CommandError as error:
        problems.append(f"gh is not ready, install it and run 'gh auth login': {error}")

    try:
        if shell.read(["gh", "release", "view", tag, "--repo", REPO]):
            problems.append(f"the release {tag} already exists in {REPO}")
    except CommandError:
        pass
    return problems


def draft(shell: Shell, paths: Paths, assume_yes: bool, ask: Callable[[str], str] = input) -> int:
    """Never tags or pushes, the tag must already be pushed by the user, and the release stays a draft."""
    version = str(semver.read(paths.version))
    tag = f"v{version}"

    problems = find_problems(shell, paths, version)
    for problem in problems:
        print(f"problem: {problem}")
    if problems:
        return EXIT_ERROR

    notes = f"## Changelog\n\n{changelog.section(paths.changelog.read_text(), version)}\n"
    shell.write([sys.executable, str(paths.image_main), "build", "--out", str(paths.iso)])
    if not shell.dry_run and not paths.iso.is_file():
        print(f"problem: the build did not leave {paths.iso}")
        return EXIT_ERROR

    print(f"draft release {tag} of {REPO}, with {paths.iso.name}")
    if not (assume_yes or shell.dry_run) and ask("create the draft? [y/N] ").strip().lower() != "y":
        print("nothing was created")
        return EXIT_ERROR

    shell.write([
        "gh", "release", "create", tag, str(paths.iso),
        "--repo", REPO, "--draft", "--verify-tag", "--title", tag, "--notes", notes,
    ])
    print(f"review it at https://github.com/{REPO}/releases and press Publish, or run: gh release edit {tag} --repo {REPO} --draft=false")
    return EXIT_OK
