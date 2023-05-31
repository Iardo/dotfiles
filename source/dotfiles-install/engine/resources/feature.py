from dataclasses import dataclass
from typing import ClassVar, Sequence

from engine.resources.base import Check, Resource, State
from engine.system.shell import System

STATE_ENABLED = "1"


@dataclass
class FeatureResource(Resource):
    """A feature of Windows, it works after a restart."""

    phase: ClassVar[str] = "features"
    name: str
    system: System

    def label(self) -> str:
        return self.name

    def check(self) -> Check:
        # Unlike Get-WindowsOptionalFeature, this class can be read without administrator rights.
        _, output = self.system.query(self.system.platform.feature_query(self.name))
        return Check(State.OK if output.strip() == STATE_ENABLED else State.NEW)

    def apply(self) -> str:
        return self.apply_all([self])[0]

    @classmethod
    def batches(cls, resources: Sequence["FeatureResource"]) -> list:
        return [list(resources)]

    @classmethod
    def apply_all(cls, resources: Sequence["FeatureResource"]) -> list:
        """All in one command, so Windows asks for the rights once."""
        system = resources[0].system
        system.run_privileged(system.platform.feature_enable([r.name for r in resources]))
        return [f"enabled {r.name}, restart Windows to use it" for r in resources]
