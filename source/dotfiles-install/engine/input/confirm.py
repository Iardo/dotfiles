import sys
from typing import Callable

YES = ("y", "yes", "s", "si", "sí")


def confirm(
    question: str,
    discard: Callable[[], None],
    ask: Callable[[str], str] = input,
    interactive: Callable[[], bool] = sys.stdin.isatty,
) -> bool:
    if not interactive():
        return False
    discard()
    return ask(f"{question} [y/N] ").strip().lower() in YES
