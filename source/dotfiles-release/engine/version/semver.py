import re
from pathlib import Path
from typing import NamedTuple

PARTS = ("major", "minor", "patch")
PATTERN = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")


class Version(NamedTuple):
    major: int
    minor: int
    patch: int

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


def parse(text: str) -> Version:
    """Only MAJOR.MINOR.PATCH, pre-release and build suffixes are not supported."""
    match = PATTERN.match(text.strip())
    if not match:
        raise ValueError(f"'{text.strip()}' is not a version like 1.2.3")
    return Version(*(int(group) for group in match.groups()))


def bump(version: Version, part: str) -> Version:
    if part == "major":
        return Version(version.major + 1, 0, 0)
    if part == "minor":
        return Version(version.major, version.minor + 1, 0)
    if part == "patch":
        return Version(version.major, version.minor, version.patch + 1)
    raise ValueError(f"part must be one of {list(PARTS)}")


def read(path: Path) -> Version:
    return parse(path.read_text())


def write(path: Path, version: Version) -> None:
    path.write_text(f"{version}\n")
