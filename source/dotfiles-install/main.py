#!/usr/bin/env python3

import sys
from typing import Optional, Sequence

from engine.config.catalog import Catalog
from engine.config.settings import remember, remembered_host
from engine.config.host import current_platform, discover_hosts, select_host
from engine.flow.context import Context
from engine.flow.executor import apply_plan
from engine.flow.phases import PHASE_BUILDERS, PHASES_APP
from engine.flow.plan import build_plan
from engine.flow.hardware import find_undeclared_firmware
from engine.flow.unlisted import find_unlisted
from engine.globals.errors import EngineError
from engine.globals.paths import Paths
from engine.input.args import parse_args
from engine.input.confirm import confirm
from engine.output.report import render_firmware, render_hosts, render_plan, render_summary, render_unlisted
from engine.system.platform import platform_for
from engine.system.shell import System

CATEGORY_BY_LIST = {"apps": "app", "hw": "hw", "sys": "sys", "dev": "dev"}
EXIT_ABORTED = 3
EXIT_DIFFERENT = 1
EXIT_ERROR = 2
EXIT_INTERRUPTED = 130


# Main
# --------------------
def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    try:
        return run(args)
    except EngineError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("\nnothing more was changed", file=sys.stderr)
        return EXIT_INTERRUPTED


def run(args) -> int:
    paths = Paths.discover()
    hosts = discover_hosts(paths)

    if args.command == "list":
        category = CATEGORY_BY_LIST.get(args.what)
        lines = render_hosts(hosts) if category is None else Catalog(paths, current_platform()).names(category)
        print("\n".join(lines))
        return 0

    host = select_host(hosts, args.host or remembered_host(paths), current_platform())
    if host.platform != current_platform():
        raise EngineError(f"host '{host.id}' is for platform '{host.platform}', this machine is '{current_platform()}'")
    system = System(platform_for(host.platform), dry_run=getattr(args, "dry_run", False))
    if system.platform.refuses_admin():
        raise EngineError("run this as your own user, it asks for administrator rights when it needs them")
    # A terminal opened before an install does not see what it added to the PATH.
    system.refresh_path()
    context = Context(paths, system, host, Catalog(paths, host.platform), backup=getattr(args, "backup", False))

    if args.command == "apply" and not args.dry_run:
        remember(paths, args.host)

    if args.command == "unlisted":
        print("\n".join(render_unlisted(find_unlisted(context))) or "everything installed is declared in the host")
        return 0

    if args.command == "hardware":
        print("\n".join(render_firmware(find_undeclared_firmware(context))) or "all the firmware the drivers can use is declared in the host")
        return 0

    plan = build_plan(context, phase_names(args), args.app)

    print(f"host {host.id}")
    for line in render_plan(plan, args.verbose):
        print(line)
    print(render_summary(plan))
    if args.verbose:
        for extra in plan.extras:
            print(f"also needed: {extra}")

    if args.command == "plan":
        return 0 if plan.in_sync() else EXIT_DIFFERENT

    pending = sum(1 for entry in plan.entries() if entry.pending)
    if pending == 0:
        return 0
    if not (args.yes or args.dry_run or confirm(f"Apply {pending} changes?", system.platform.discard_input)):
        print("nothing was changed, answer y at the question or use --yes")
        return EXIT_ABORTED

    failed = apply_plan(plan, system)
    if not args.dry_run:
        print("\n".join(render_unlisted(find_unlisted(context))))
    for message in failed:
        print(f"failed: {message}")
    return EXIT_ERROR if failed else 0


def phase_names(args) -> list:
    if args.phases:
        return args.phases
    return list(PHASES_APP) if args.app else list(PHASE_BUILDERS)


if __name__ == "__main__":
    sys.exit(main())
