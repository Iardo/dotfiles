from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import ClassVar, Optional, Sequence


class State(Enum):
    OK = "ok"
    NEW = "new"
    CHANGE = "change"
    CONFLICT = "conflict"
    SKIP = "skip"


@dataclass(frozen=True)
class Check:
    state: State
    detail: str = ""


class Resource(ABC):
    """One thing a host needs, which can say whether it is in place and put it there."""

    phase: ClassVar[str]
    hook: Optional[str] = None
    # A resource that changes the disk without a command is skipped by a dry run, which can only print commands.
    writes_directly: ClassVar[bool] = False

    @abstractmethod
    def label(self) -> str: ...

    @abstractmethod
    def check(self) -> Check: ...

    @abstractmethod
    def apply(self) -> str:
        """Brings the resource in place and returns a short message."""

    def pending(self, check: Check) -> bool:
        return check.state in (State.NEW, State.CHANGE)

    @classmethod
    def batches(cls, resources: Sequence["Resource"]) -> list:
        """The groups that apply together, one that fails does not stop the others."""
        return [[resource] for resource in resources]

    @classmethod
    def apply_all(cls, resources: Sequence["Resource"]) -> list:
        """Override when applying together is cheaper, like one package transaction."""
        return [resource.apply() for resource in resources]
