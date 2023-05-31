import re
from dataclasses import dataclass
from typing import Optional

PATTERN = re.compile(r"RESULT bootstrap=(-?\d+) plan=(-?\d+)")


@dataclass(frozen=True)
class Verdict:
    bootstrap: int
    plan: int

    @property
    def passed(self) -> bool:
        return self.bootstrap == 0 and self.plan == 0

    def summary(self) -> str:
        parts = [
            f"bootstrap {'ok' if self.bootstrap == 0 else f'failed with {self.bootstrap}'}",
            f"plan {'in sync' if self.plan == 0 else f'differs, exit {self.plan}'}",
        ]
        return ", ".join(parts)


def read_verdict(console: str) -> Optional[Verdict]:
    """The last RESULT line of the serial console, None when the machine never got to report."""
    matches = PATTERN.findall(console)
    return Verdict(int(matches[-1][0]), int(matches[-1][1])) if matches else None
