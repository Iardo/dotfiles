import shlex
from typing import Callable

from engine.globals.errors import CommandError
from engine.flow.plan import Plan
from engine.system.shell import System


def apply_plan(plan: Plan, system: System, out: Callable[[str], None] = print) -> list:
    """Applies every phase and returns the hooks that failed, one failed hook does not stop the rest."""
    failed = []
    for planned in plan.phases:
        # Earlier phases change the machine, a folder or a group may exist now, so it is checked again.
        pending = [entry.resource for entry in planned.entries if entry.resource.pending(entry.resource.check())]
        if not pending:
            continue

        for kind in dict.fromkeys(type(resource) for resource in pending):
            same_kind = [resource for resource in pending if type(resource) is kind]
            for message in kind.apply_all(same_kind):
                out(f"{planned.phase.name:<8} {message}")
        failed += _run_hooks(planned.phase.hooks, {r.hook for r in pending if r.hook}, system, out)
    return failed


def _run_hooks(hooks: dict, triggered: set, system: System, out: Callable[[str], None]) -> list:
    failed = []
    for name, command in hooks.items():
        if name in triggered:
            out(f"hook     {command}")
            try:
                system.run_privileged(shlex.split(command))
            except CommandError as error:
                out(f"hook     failed: {error}")
                failed.append(f"hook '{name}': {error}")
    return failed
