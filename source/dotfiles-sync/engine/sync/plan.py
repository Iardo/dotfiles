import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from engine.globals.config import Profile
from engine.globals.paths import Paths


@dataclass(frozen=True)
class Action:
    kind: str
    path: Path
    detail: str = ""
    other: Optional[Path] = None

    def label(self) -> str:
        suffix = f"  ({self.detail})" if self.detail else ""
        return f"{self.kind} -> {self.path}{suffix}"


def is_included(paths: Paths, profile: Profile, repo: str, sync_repo: Optional[str] = None) -> bool:
    if profile.includes and not any(repo == folder or repo.startswith(f"{folder}/") for folder in profile.includes):
        return False
    return not profile.only_existing or (paths.sync / (sync_repo or repo)).is_dir()


def plan_repo(paths: Paths, profile: Profile, repo: str, sync_repo: Optional[str] = None) -> list:
    """The changes for one project, `sync_repo` is its folder in the synced tree when that is not the same path."""
    sync_repo = sync_repo or repo
    actions = []
    for sub in profile.dirs:
        folder = paths.sync / sync_repo / sub
        if not folder.is_dir():
            actions.append(Action("mkdir", folder))

    project = paths.works / repo
    parents = []
    for link in profile.links:
        parent = (project / link.path).parent
        if parent not in parents and not parent.is_dir():
            parents.append(parent)
            actions.append(Action("mkdir", parent))

    for link in profile.links:
        target = paths.sync / sync_repo / link.target
        if link.optional and not target.exists():
            continue
        old = project / link.moved_from if link.moved_from else None
        if old and old.is_symlink() and Path(os.path.realpath(old)) == Path(os.path.realpath(target)):
            actions.append(Action("unlink", old, "moved to " + link.path))
        actions.extend(_plan_link(project / link.path, target))

    exclude = project / ".git" / "info" / "exclude"
    if profile.excluded and exclude.parent.parent.is_dir():
        current = exclude.read_text().splitlines() if exclude.is_file() else []
        actions.extend(Action("exclude", exclude, line) for line in profile.excluded if line not in current)
    return actions


def _plan_link(link: Path, target: Path) -> list:
    if link.is_symlink():
        if Path(os.path.realpath(link)) == Path(os.path.realpath(target)):
            return []
        return [Action("conflict", link, f"points to {os.readlink(link)}")]
    if not link.exists():
        return [Action("link", link, other=target)]
    if not link.is_dir():
        return [Action("conflict", link, "is a file")]

    actions = _plan_merge(link, target)
    if any(action.kind == "conflict" for action in actions):
        return [action for action in actions if action.kind == "conflict"]
    actions.append(Action("link", link, "replaces the folder", other=target))
    return actions


def _plan_merge(source: Path, target: Path) -> list:
    """Moves what is inside source into target, going into the folders both sides have."""
    actions = []
    for child in sorted(source.iterdir()):
        destination = target / child.name
        if not destination.exists():
            actions.append(Action("move", child, other=destination))
        elif child.is_dir() and destination.is_dir():
            actions.extend(_plan_merge(child, destination))
        else:
            actions.append(Action("conflict", child, f"{destination} already exists"))
    return actions


def apply_action(action: Action) -> None:
    if action.kind == "mkdir":
        action.path.mkdir(parents=True, exist_ok=True)
    elif action.kind == "move":
        action.other.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(action.path), str(action.other))
    elif action.kind == "unlink":
        action.path.unlink()
    elif action.kind == "exclude":
        action.path.parent.mkdir(parents=True, exist_ok=True)
        with action.path.open("a") as handle:
            handle.write(action.detail + "\n")
    elif action.kind == "link":
        if action.path.is_dir() and not action.path.is_symlink():
            _remove_empty_folders(action.path)
        action.path.symlink_to(action.other)


def _remove_empty_folders(folder: Path) -> None:
    """Fails with the first file it finds, so nothing that was not moved is ever deleted."""
    for root, dirs, _ in os.walk(folder, topdown=False):
        for name in dirs:
            (Path(root) / name).rmdir()
    folder.rmdir()
