import shlex
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

from engine.globals.errors import CommandError, EngineError, PackagesFailed
from engine.flow.plan import CHECKS_AT_ONCE, Plan
from engine.system.shell import System


def apply_plan(plan: Plan, system: System, out: Callable[[str], None] = print) -> list:
    """Applies every phase and returns what failed, a failure does not stop the rest."""
    failed = []
    for planned in plan.phases:
        # Earlier phases change the machine, a folder or a group may exist now, so it is checked again.
        resources = [entry.resource for entry in planned.entries]
        with ThreadPoolExecutor(CHECKS_AT_ONCE) as pool:
            checks = list(pool.map(lambda resource: resource.check(), resources))
        pending = [resource for resource, check in zip(resources, checks) if resource.pending(check)]
        if not pending:
            continue

        for kind in dict.fromkeys(type(resource) for resource in pending):
            same_kind = [resource for resource in pending if type(resource) is kind]
            if system.dry_run and kind.writes_directly:
                for resource in same_kind:
                    out(f"would    {planned.phase.name} {resource.label()}")
                continue
            for batch in kind.batches(same_kind):
                try:
                    messages = kind.apply_all(batch)
                except PackagesFailed as error:
                    messages = [f"installed {r.name}" for r in batch if r.target() not in error.failed]
                    failed.append(f"packages: {error}")
                except (EngineError, OSError) as error:
                    messages = []
                    failed.append(f"{planned.phase.name} {', '.join(r.label() for r in batch)}: {error}")
                    out(f"{planned.phase.name:<8} failed, the rest goes on")
                for message in messages:
                    out(f"{planned.phase.name:<8} {message}")
        system.refresh_path()
        failed += _run_hooks(planned.phase.hooks, {r.hook for r in pending if r.hook}, system, out)
        # What it prepares is where the installers write, going on would put files in the wrong place.
        if planned.phase.name == "prepare" and failed:
            out("stopped, nothing else is applied until prepare works")
            break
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
