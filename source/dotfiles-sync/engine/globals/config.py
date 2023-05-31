from dataclasses import dataclass

DIRS_IGNORED = ("_",)
DIRS_PRUNED = (".git", "node_modules", "vendor")


@dataclass(frozen=True)
class Link:
    """`path` is relative to the project and `target` to the project folder in the synced tree, an empty target is that folder itself."""

    path: str
    target: str = ""
    optional: bool = False


@dataclass(frozen=True)
class Profile:
    """`only_existing` leaves out the projects that have no folder in the synced tree, the folder is never created for them."""

    name: str
    folder: str
    links: tuple
    dirs: tuple = ()
    only_existing: bool = False
    skipped: tuple = ()
    skipped_names: tuple = ()


BRUNO = Profile(
    name="bruno",
    folder="bruno-sync",
    links=(Link(".bruno-sync"),),
    only_existing=True,
)

BACKUPS = Profile(
    name="backups",
    folder="bckup-sync/iardo-desktop-dev/works",
    links=(Link("database/backups"),),
    only_existing=True,
)

SPECS = Profile(
    name="specs",
    folder="specs-sync",
    dirs=("plans", "specs/todo", "specs/done", "temps"),
    links=(
        Link(".llms/plans", "plans"),
        Link(".llms/specs", "specs"),
        Link(".llms/temps", "temps"),
        Link(".llms/env.md", "env.md", optional=True),
        Link(".llms/mem.md", "mem.md", optional=True),
    ),
    skipped=(
        "iardo/software/gitrepo/.llms",
        "iardo/software/gitrepo/tpl-llms",
    ),
    skipped_names=("--temp",),
)

PROFILES = {profile.name: profile for profile in (BACKUPS, BRUNO, SPECS)}
