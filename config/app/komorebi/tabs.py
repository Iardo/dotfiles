"""
The tabbed layout of i3 on top of the stacks of komorebi, the AutoHotkey keys call it.
"""

import json
import os
import subprocess
import sys


def komorebic(*args: str) -> str:
    program = os.path.join(os.environ["ProgramFiles"], "komorebi", "bin", "komorebic.exe")
    done = subprocess.run(
        [program, *args], capture_output=True, encoding="utf-8", check=True, creationflags=subprocess.CREATE_NO_WINDOW
    )
    return done.stdout


def focused(ring: dict) -> dict:
    return ring["elements"][ring["focused"]]


def current() -> dict:
    return focused(focused(json.loads(komorebic("state"))["monitors"])["workspaces"])


def group(window: dict) -> str:
    """
    The stack a window of the media workspace goes in, mpv has one of its own.
    """
    return "mpv" if window["exe"].lower() == "mpv.exe" else ""


def focus_container(index: int) -> None:
    for _ in range(len(current()["containers"]["elements"])):
        workspace = current()
        at = workspace["containers"]["focused"]
        if at == index:
            return
        rows = workspace["layout"] == {"Default": "Rows"}
        back, ahead = ("up", "down") if rows else ("left", "right")
        komorebic("focus", back if at > index else ahead)


def regroup() -> None:
    """
    One stack for mpv and one for the rest, one change at a time until nothing is out of place.
    """
    for _ in range(20):
        workspace = current()
        containers = workspace["containers"]["elements"]
        groups = [{group(window) for window in container["windows"]["elements"]} for container in containers]
        back = "up" if workspace["layout"] == {"Default": "Rows"} else "left"
        mixed = next((index for index, found in enumerate(groups) if len(found) > 1), None)
        if mixed is not None:
            focus_container(mixed)
            for _ in containers[mixed]["windows"]["elements"]:
                if group(focused(focused(current()["containers"])["windows"])) == "mpv":
                    break
                komorebic("cycle-stack", "next")
            komorebic("unstack")
            continue
        pairs = [(first, second) for second in range(len(groups)) for first in range(second) if groups[first] == groups[second]]
        if not pairs:
            return
        first, second = pairs[0]
        focus_container(second)
        komorebic("move" if second - first > 1 else "stack", back)


def move(workspace: dict, direction: str) -> None:
    """
    The move of i3, tabs are reordered and the one at the end leaves them.
    """
    ring = workspace["containers"]
    windows = focused(ring)["windows"]
    horizontal = direction in ("left", "right")
    back = direction in ("left", "up")
    rows = workspace["layout"] == {"Default": "Rows"}
    if len(windows["elements"]) > 1:
        end = 0 if back else len(windows["elements"]) - 1
        if horizontal and windows["focused"] != end:
            komorebic("cycle-stack-index", "previous" if back else "next")
            return
        komorebic("unstack")
        komorebic("change-layout", "columns" if horizontal else "rows")
        # The window leaves to the right or below, the other side is one more move.
        if back:
            komorebic("move", direction)
        return
    if horizontal == rows and len(ring["elements"]) > 1:
        # Across the line of windows, i3 turns it into the other one.
        komorebic("change-layout", "columns" if horizontal else "rows")
        if ring["focused"] != (0 if back else len(ring["elements"]) - 1):
            komorebic("move", direction)
        return
    neighbor = ring["focused"] + (-1 if back else 1)
    beside = horizontal != rows and 0 <= neighbor < len(ring["elements"])
    if beside and len(ring["elements"][neighbor]["windows"]["elements"]) > 1:
        komorebic("stack", direction)
    else:
        komorebic("move", direction)


def main(action: str, *args: str) -> None:
    if action == "follow":
        komorebic("focus-workspace", args[0])
    workspace = current()
    containers = workspace["containers"]["elements"]
    tabbed = len(containers) == 1 and len(containers[0]["windows"]["elements"]) > 1
    # New windows join the tabs, like in i3.
    appends = workspace.get("window_container_behaviour") == "Append"
    if workspace.get("name") == "media" and action in ("follow", "join", "tab"):
        regroup()
    elif action in ("follow", "join"):
        # A window a rule moves, or one open before komorebi, gets its own block.
        if appends and len(containers) > 1:
            komorebic("stack-all")
    elif action == "tab":
        komorebic("stack-all")
        if not appends:
            komorebic("toggle-workspace-window-container-behaviour")
    elif action == "split":
        if appends:
            komorebic("toggle-workspace-window-container-behaviour")
        if tabbed:
            komorebic("unstack-all")
        else:
            rows = workspace["layout"] == {"Default": "Rows"}
            komorebic("change-layout", "columns" if rows else "rows")
    elif action.startswith("move-"):
        move(workspace, action.removeprefix("move-"))
    elif action in ("left", "right") and containers:
        windows = focused(workspace["containers"])["windows"]
        end = 0 if action == "left" else len(windows["elements"]) - 1
        if tabbed or windows["focused"] != end:
            komorebic("cycle-stack", "previous" if action == "left" else "next")
        else:
            komorebic("focus", action)
    else:
        komorebic("focus", action)


if __name__ == "__main__":
    main(*sys.argv[1:])
