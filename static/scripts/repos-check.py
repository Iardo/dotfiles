#!/usr/bin/env python3

"""
Tells which repos of `~/works` are behind their remote, or no longer match it after a rebase there.
It only lists them, `--update` also brings them up to date, and `--here` checks the repo of the current folder.
"""

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path.home() / "works"
# With --here the remote is asked again only after these seconds, entering a folder must be quick.
FETCH_MAX_AGE = 600
FETCH_TIMEOUT = 60
FETCH_TIMEOUT_HERE = 10
FETCH_WORKERS = 8
FOLDERS_SKIPPED = {"node_modules"}

BEHIND = "behind"
DIVERGED = "diverged"
ERROR = "error"
GONE = "gone"
OK = "ok"
REWRITTEN = "rewritten"

COLORS = {BEHIND: "33", DIVERGED: "35", ERROR: "31", GONE: "31", OK: "32", REWRITTEN: "31"}


@dataclass
class Repo:
    path: Path
    branch: str = ""
    upstream: str = ""
    state: str = OK
    ahead: int = 0
    behind: int = 0
    dirty: bool = False
    detail: str = ""
    commits: list[str] = field(default_factory=list)


def git(path: Path, *args: str, timeout: int | None = None) -> tuple[bool, str]:
    # Nothing may stop to ask for a password, it would hang the scan or the shell.
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    try:
        done = subprocess.run(
            ["git", "-C", str(path), *args], capture_output=True, encoding="utf-8", errors="replace",
            env=env, stdin=subprocess.DEVNULL, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False, "timed out"
    return done.returncode == 0, (done.stdout if done.returncode == 0 else done.stderr).strip()


def find_repos(root: Path) -> list[Path]:
    found = []
    for folder, folders, files in os.walk(root):
        if ".git" in folders or ".git" in files:
            found.append(Path(folder))
            folders.clear()
        else:
            folders[:] = [name for name in folders if name not in FOLDERS_SKIPPED]
    return sorted(found)


def fetched_recently(path: Path) -> bool:
    ok, name = git(path, "rev-parse", "--git-path", "FETCH_HEAD")
    file = path / name
    return ok and file.exists() and time.time() - file.stat().st_mtime < FETCH_MAX_AGE


def check(path: Path, fetch: bool, timeout: int) -> Repo:
    repo = Repo(path)
    ok, repo.branch = git(path, "symbolic-ref", "--short", "HEAD")
    if not ok:
        # A detached HEAD follows no branch.
        repo.branch = "detached"
        return repo

    ok, remote = git(path, "config", f"branch.{repo.branch}.remote")
    remote = remote if ok else "origin"
    # "." is a local upstream, there is no remote to ask.
    if remote == "." or not git(path, "remote", "get-url", remote)[0]:
        return repo

    failed = ""
    if fetch:
        ok, output = git(path, "fetch", "--prune", "--quiet", remote, timeout=timeout)
        failed = "" if ok else (output.splitlines() or ["fetch failed"])[0]

    ok, upstream = git(path, "rev-parse", "--abbrev-ref", f"{repo.branch}@{{upstream}}")
    repo.upstream = upstream if ok else f"{remote}/{repo.branch}"
    if not git(path, "rev-parse", "--verify", "--quiet", f"refs/remotes/{repo.upstream}")[0]:
        # Only a branch that had an upstream lost it, a new local one was never pushed.
        if git(path, "config", f"branch.{repo.branch}.merge")[0]:
            repo.state, repo.detail = GONE, "the branch is no longer in the remote"
    else:
        compare(repo)

    # Without the remote the counts are the ones of the last fetch, it has to be said.
    if failed:
        repo.state, repo.detail = ERROR, failed
    return repo


def compare(repo: Repo) -> None:
    ok, counts = git(repo.path, "rev-list", "--left-right", "--count", f"HEAD...{repo.upstream}")
    if not ok:
        repo.state, repo.detail = ERROR, counts
        return
    repo.ahead, repo.behind = (int(count) for count in counts.split())
    if not repo.behind:
        return
    repo.dirty = bool(git(repo.path, "status", "--porcelain", "--untracked-files=no")[1])
    if not repo.ahead:
        repo.state = BEHIND
        return
    repo.commits = git(repo.path, "log", "--oneline", f"{repo.upstream}..HEAD")[1].splitlines()
    repo.state = REWRITTEN if is_rewritten(repo) else DIVERGED


def is_rewritten(repo: Repo) -> bool:
    """If the commits only here came from the remote, which then changed its history."""
    ok, base = git(repo.path, "merge-base", "HEAD", repo.upstream)
    if not ok:
        return True
    # The fork point looks at where the remote branch was before, in its reflog.
    ok, fork = git(repo.path, "merge-base", "--fork-point", f"refs/remotes/{repo.upstream}", "HEAD")
    if ok and fork != base:
        return True
    # The same changes with other hashes.
    ok, marks = git(repo.path, "cherry", repo.upstream, "HEAD")
    return ok and bool(marks) and all(line.startswith("-") for line in marks.splitlines())


def paint(text: str, color: str) -> str:
    if not sys.stdout.isatty() or "NO_COLOR" in os.environ:
        return text
    return f"\033[{color}m{text}\033[0m"


def describe(repo: Repo) -> str:
    texts = {
        BEHIND: f"{repo.behind} behind",
        DIVERGED: f"diverged, {repo.ahead} local and {repo.behind} remote",
        ERROR: repo.detail,
        GONE: repo.detail,
        OK: f"up to date, {repo.ahead} not pushed" if repo.ahead else "up to date",
        REWRITTEN: f"remote rewritten, {repo.ahead} old and {repo.behind} new",
    }
    changes = ", uncommitted changes" if repo.dirty else ""
    return f"[{repo.branch}] {paint(texts[repo.state] + changes, COLORS[repo.state])}"


def print_tree(root: Path, repos: list[Repo]) -> None:
    tree: dict = {}
    for repo in repos:
        *folders, name = repo.path.relative_to(root).parts or (repo.path.name,)
        node = tree
        for folder in folders:
            node = node.setdefault(folder, {})
        node[name] = repo

    def walk(node: dict, prefix: str) -> None:
        for index, (name, child) in enumerate(sorted(node.items())):
            last = index == len(node) - 1
            text = f"{name} {describe(child)}" if isinstance(child, Repo) else f"{name}/"
            print(f"{prefix}{'└── ' if last else '├── '}{text}")
            if not isinstance(child, Repo):
                walk(child, prefix + ("    " if last else "│   "))

    print(root)
    walk(tree, "")


def confirm(question: str) -> bool:
    if not sys.stdin.isatty():
        return False
    try:
        return input(f"{question} [y/N] ").strip().lower() == "y"
    except (EOFError, KeyboardInterrupt):
        print()
        return False


def update(repo: Repo) -> None:
    if repo.state == BEHIND:
        # Only moves forward, what cannot is left as it was.
        ok, output = git(repo.path, "merge", "--ff-only", repo.upstream)
    elif repo.state in (DIVERGED, REWRITTEN):
        print(f"\n{repo.path} {describe(repo)}")
        print("  reset --hard drops these local commits:")
        for commit in repo.commits:
            print(f"    {commit}")
        if repo.dirty:
            print(paint("  and the uncommitted changes, they cannot be recovered.", COLORS[ERROR]))
        if not confirm(f"  git reset --hard {repo.upstream}?"):
            print("  skipped")
            return
        ok, output = git(repo.path, "reset", "--hard", repo.upstream)
    else:
        return
    result = paint("updated", COLORS[OK]) if ok else paint(output, COLORS[ERROR])
    print(f"{repo.path}: {result}")


def check_here(fetch: bool) -> list[Repo]:
    ok, top = git(Path.cwd(), "rev-parse", "--show-toplevel")
    if not ok:
        return []
    path = Path(top)
    repo = check(path, fetch and not fetched_recently(path), FETCH_TIMEOUT_HERE)
    if repo.state != OK:
        print(f"{path.name} {describe(repo)}")
        if repo.state != ERROR:
            print("  update it with: repos-check --here --update")
    return [repo]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="list the repos that are up to date too")
    parser.add_argument("--here", action="store_true", help="only the repo of the current folder, quiet when current")
    parser.add_argument("--no-fetch", action="store_true", help="compare with the last fetch, without the network")
    parser.add_argument("--root", type=Path, default=ROOT, help="folder to scan, ~/works")
    parser.add_argument("--update", action="store_true", help="fast forward, and ask before every reset --hard")
    args = parser.parse_args()
    # The tree lines are not in the encoding of a redirected Windows console.
    sys.stdout.reconfigure(encoding="utf-8")

    if args.here:
        repos = check_here(not args.no_fetch)
    else:
        root = args.root.expanduser().resolve()
        paths = find_repos(root)
        with ThreadPoolExecutor(FETCH_WORKERS) as pool:
            repos = list(pool.map(lambda path: check(path, not args.no_fetch, FETCH_TIMEOUT), paths))
        shown = [repo for repo in repos if args.all or repo.state != OK]
        if shown:
            print_tree(root, shown)
        outdated = sum(repo.state != OK for repo in repos)
        print(f"{len(repos)} repos, {outdated} to look at")

    if args.update:
        for repo in repos:
            update(repo)


if __name__ == "__main__":
    main()
