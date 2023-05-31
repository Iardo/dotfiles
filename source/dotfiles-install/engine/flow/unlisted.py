from fnmatch import fnmatch

from engine.flow.context import Context
from engine.flow.plan import build_plan


def declared_packages(context: Context) -> set:
    plan = build_plan(context, ["repos", "packages"])
    return {getattr(entry.resource, "name", None) for entry in plan.entries()}


def find_unlisted(context: Context) -> list:
    """Packages the user installed that nothing in the host declares."""
    declared = declared_packages(context)
    unlisted = set(context.manager.user_installed()) - declared
    kept = [name for name in unlisted if not any(fnmatch(name, pattern) for pattern in context.host.ignore)]
    return sorted(kept, key=str.lower)
