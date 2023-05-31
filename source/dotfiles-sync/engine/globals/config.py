from dataclasses import dataclass

DIRS_IGNORED = ("_",)
DIRS_PRUNED = (".git", "node_modules", "vendor")


@dataclass(frozen=True)
class Link:
    """`path` is relative to the project and `target` to the project folder in the synced tree, an empty target is that folder itself.
    `moved_from` is where the link used to be, it is removed when it still points at the same target."""

    path: str
    target: str = ""
    optional: bool = False
    moved_from: str = ""


@dataclass(frozen=True)
class Profile:
    """`only_existing` leaves out the projects that have no folder in the synced tree, the folder is never created for them.
    `includes` keeps only the projects under those folders of `works`, empty means every project.
    `excluded` are the paths added to `.git/info/exclude` of each project, so its links never show up in git."""

    name: str
    folder: str
    links: tuple
    dirs: tuple = ()
    only_existing: bool = False
    includes: tuple = ()
    excluded: tuple = ()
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
    includes=("rootstack",),
    dirs=("plans", "specs", "temps"),
    links=(
        Link("docs/plans", "plans", moved_from=".llms/plans"),
        Link("docs/specs", "specs", moved_from=".llms/specs"),
        Link("temps", "temps", moved_from=".llms/temps"),
        Link(".llms/env.md", "env.md", optional=True),
        Link(".llms/mem.md", "mem.md", optional=True),
    ),
    excluded=("/docs/plans", "/docs/specs", "/temps"),
    skipped=(
        "iardo/software/gitrepo/.llms",
        "iardo/software/gitrepo/tpl-llms",
    ),
    skipped_names=("--temp",),
)

PROFILES = {profile.name: profile for profile in (BACKUPS, BRUNO, SPECS)}
