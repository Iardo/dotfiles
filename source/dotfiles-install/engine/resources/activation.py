from dataclasses import dataclass
from typing import ClassVar

from engine.resources.base import Check, Resource, State
from engine.system.shell import System


@dataclass
class ActivationResource(Resource):
    """The installer never activates Windows, it only opens the page where the user does it."""

    phase: ClassVar[str] = "machine"
    system: System

    def label(self) -> str:
        return "Windows activation"

    def check(self) -> Check:
        _, output = self.system.query(self.system.platform.activation_query())
        if output.strip() == "True":
            return Check(State.OK)
        return Check(State.CHANGE, "is not activated")

    def apply(self) -> str:
        self.system.run(self.system.platform.activation_open())
        return "opened the activation page of Settings, activate Windows there"
