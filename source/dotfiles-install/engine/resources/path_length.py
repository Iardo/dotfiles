from dataclasses import dataclass
from typing import ClassVar

from engine.globals.errors import CommandError
from engine.resources.base import Check, Resource, State
from engine.system.shell import System

# Past about this Windows starts programs without the PATH of the user, only with the one of the machine.
LENGTH_PATH_MAX = 4095
# It fails before the limit, while there is still room to do something about it.
LENGTH_PATH_WARN = 3800


@dataclass
class PathLengthResource(Resource):
    """Every installer can add to the PATH, and Windows says nothing when it gets too long."""

    phase: ClassVar[str] = "path"
    # A dry run only says it would look, apply changes nothing and only fails.
    writes_directly: ClassVar[bool] = True
    system: System

    def label(self) -> str:
        return f"keeps the PATH under {LENGTH_PATH_WARN} characters"

    def check(self) -> Check:
        length = self._length()
        return Check(State.CHANGE, f"{length} characters") if length > LENGTH_PATH_WARN else Check(State.OK)

    def apply(self) -> str:
        raise CommandError(
            f"the PATH has {self._length()} characters, past about {LENGTH_PATH_MAX} Windows drops the one of the user, "
            "remove folders from it"
        )

    def _length(self) -> int:
        """The one of the machine and the one of the user, joined as a program gets them."""
        outputs = [self.system.query(self.system.platform.path_query(scope))[1] for scope in ("Machine", "User")]
        return len(";".join(entry for output in outputs for entry in output.strip().split(";") if entry))
