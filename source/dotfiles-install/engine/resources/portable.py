import os
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from engine.resources.base import Check, Resource, State
from engine.system.shell import System

@dataclass
class PortablePathResource(Resource):
    """
    A portable program that winget could not link goes to the PATH with its own folder, and many make it too long.
    The programs are linked in the folder of winget instead. A folder with a .dll stays,
    Windows looks for the library next to the link and would not find it.
    """

    phase: ClassVar[str] = "portables"
    writes_directly: ClassVar[bool] = True
    winget: Path
    system: System

    def label(self) -> str:
        return "links winget programs to keep the PATH short"

    def check(self) -> Check:
        folders = self._linkable()
        return Check(State.CHANGE, f"{len(folders)} folders in the PATH") if folders else Check(State.OK)

    def apply(self) -> str:
        links = self.winget / "Links"
        links.mkdir(parents=True, exist_ok=True)
        linked = [folder for folder in self._linkable() if self._link(Path(folder), links)]
        if linked:
            self.system.run(self.system.platform.path_remove(linked, "User"))
        if str(links) not in self._entries("User"):
            self.system.run(self.system.platform.path_add(str(links)))
        return f"linked the programs of {len(linked)} folders, sign out so every app reads the new PATH"

    def _entries(self, scope: str) -> list:
        _, output = self.system.query(self.system.platform.path_query(scope))
        return [entry for entry in output.strip().split(";") if entry]

    def _linkable(self) -> list:
        """The PATH entries of winget packages that can leave it, one that no longer exists leaves too."""
        packages = self.winget / "Packages"
        entries = [entry for entry in self._entries("User") if Path(entry).is_relative_to(packages)]
        return [entry for entry in entries if not any(Path(entry).glob("*.dll"))]

    def _link(self, folder: Path, links: Path) -> bool:
        """False when a real file has the name of a program, its folder then stays in the PATH."""
        complete = True
        for program in sorted(folder.glob("*.exe")):
            link = links / program.name
            if link.is_symlink():
                link.unlink()
            if link.exists():
                complete = False
                continue
            os.symlink(program, link)
        return complete
