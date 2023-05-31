from collections import Counter

from engine.flow.plan import Plan
from engine.resources.base import State


def render_plan(plan: Plan, verbose: bool) -> list:
    lines = []
    for planned in plan.phases:
        for entry in planned.entries:
            if entry.check.state is State.OK and not verbose:
                continue
            detail = f"  ({entry.check.detail})" if entry.check.detail else ""
            lines.append(f"{planned.phase.name:<8} {entry.check.state.value:<8} {entry.resource.label()}{detail}")
    return lines


def render_summary(plan: Plan) -> str:
    counts = Counter(entry.check.state.value for entry in plan.entries())
    return ", ".join(f"{count} {state}" for state, count in sorted(counts.items())) or "nothing to do"


def render_unlisted(names: list) -> list:
    if not names:
        return []
    return [
        "installed on the system but not in the host, remove the ones you do not want yourself:",
        *[f"  {name}" for name in names],
    ]


def render_firmware(names: list) -> list:
    if not names:
        return []
    return [
        "firmware the loaded drivers can use, from packages the host does not declare, some may come in as dependencies:",
        *[f"  {name}" for name in names],
    ]


def render_hosts(hosts: dict) -> list:
    return [f"{host.id:<22} {host.machine_label:<16} {host.platform:<5} {host.distribution}" for host in hosts.values()]
