from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Optional, Sequence

from engine.config.host import AppRef
from engine.flow.context import Context
from engine.flow.phases import PHASE_BUILDERS, AppChoice, Phase
from engine.globals.errors import ConfigError
from engine.resources.base import Check, Resource, State


@dataclass(frozen=True)
class Entry:
    resource: Resource
    check: Check

    @property
    def pending(self) -> bool:
        return self.resource.pending(self.check)


@dataclass(frozen=True)
class PlannedPhase:
    phase: Phase
    entries: tuple


@dataclass(frozen=True)
class Plan:
    phases: tuple
    extras: tuple = ()

    def entries(self) -> list:
        return [entry for planned in self.phases for entry in planned.entries]

    def in_sync(self) -> bool:
        return all(entry.check.state is State.OK for entry in self.entries())


CHECKS_AT_ONCE = 8


def build_plan(context: Context, phase_names: Sequence[str], only_apps: Optional[Sequence[str]] = None) -> Plan:
    wanted = tuple(only_apps or ())
    listed = [("app", ref) for ref in context.host.apps]
    listed += [(category, AppRef(name)) for category, name in context.host.named()]

    unknown = [item for item in wanted if not any(item in (str(ref), ref.name) for _, ref in listed)]
    if unknown:
        raise ConfigError(f"host '{context.host.id}' does not list {unknown}")

    choices = [
        AppChoice(context.catalog.get(ref.name, category), ref.version, category)
        for category, ref in listed
        if not wanted or ref.name in wanted or str(ref) in wanted
    ]
    choices, extras = _with_requirements(context, choices)

    started = []
    # A check only reads and mostly waits for another program, so they all run together, the phases too.
    with ThreadPoolExecutor(CHECKS_AT_ONCE) as pool:
        for name in PHASE_BUILDERS:
            if name not in phase_names:
                continue
            phase = PHASE_BUILDERS[name](context, choices)
            checks = pool.map(lambda resource: resource.check(), phase.resources)
            started.append((phase, checks))
        planned = [
            PlannedPhase(phase, tuple(Entry(resource, check) for resource, check in zip(phase.resources, checks)))
            for phase, checks in started
        ]
    return Plan(tuple(planned), extras)


def _with_requirements(context: Context, choices: list) -> tuple:
    """Adds what the chosen apps require, even when the host does not list it."""
    present = {(choice.category, choice.app.name) for choice in choices}
    extras = []
    queue = list(choices)
    while queue:
        choice = queue.pop(0)
        for requirement in choice.app.requires:
            category, _, name = requirement.partition("/")
            if (category, name) in present:
                continue
            required = AppChoice(context.catalog.get(name, category), None, category, choice.app.name)
            present.add((category, name))
            choices.append(required)
            queue.append(required)
            extras.append(f"{requirement}, needed by {choice.app.name}")
    return choices, tuple(extras)
