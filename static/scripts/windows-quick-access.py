#!/usr/bin/env python3

# Keeps the folders pinned to the side bar of the Explorer in one order, what else is pinned goes after them.
# Windows only pins at the end, so what goes after them is unpinned and pinned again in its order.
# `plan` shows what is out of place and fails when there is something, `apply` fixes it.

import json
import os
import subprocess
import sys
from pathlib import Path

# The names Windows has for its folders, so one moved to another disk is still found.
WANTED = (
    "shell:Profile",
    str(Path.home() / "works"),
    "shell:Downloads",
    "shell:Desktop",
    "shell:Personal",
    "shell:My Pictures",
    "shell:My Music",
    "shell:My Video",
    "shell:MyComputerFolder",
)

# The pinned folders, `Home` is the old name of Quick Access.
LIST = (
    "[Console]::OutputEncoding = [Text.Encoding]::UTF8; $shell = New-Object -ComObject Shell.Application; "
    "$items = @($shell.Namespace('shell:::{679f85cb-0220-4080-b29b-5540cc05aab6}').Items() | "
    "Where-Object { $_.IsFolder -and $_.ExtendedProperty('System.Home.IsPinned') }); "
)
# The paths of the wanted folders, one that does not exist stops it.
RESOLVE = (
    "$ErrorActionPreference = 'Stop'; $wanted = @($env:PIN_WANTED -split '\\|' | ForEach-Object { "
    "$folder = $shell.Namespace($_); if (-not $folder) { throw \"there is no folder $_\" }; $folder.Self.Path }); "
)
# A folder that cannot be opened now, like a network one, stays where it is, it could not be pinned again.
PIN = (
    "$others = @($items | ForEach-Object Path | Where-Object { $wanted -notcontains $_ -and $shell.Namespace($_) }); "
    "$items | Where-Object { $wanted -contains $_.Path -or $others -contains $_.Path } | "
    "ForEach-Object { $_.InvokeVerb('unpinfromhome') }; Start-Sleep 1; "
    "foreach ($path in $wanted + $others) { $shell.Namespace($path).Self.InvokeVerb('pintohome'); Start-Sleep -Milliseconds 300 }"
)


def powershell(script: str) -> str:
    return subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PIN_WANTED": "|".join(WANTED)},
        check=True,
    ).stdout


def state() -> dict:
    """The pinned paths and the ones wanted first."""
    result = "ConvertTo-Json -Compress @{ pinned = @($items | ForEach-Object Path); wanted = $wanted }"
    return json.loads(powershell(LIST + RESOLVE + result))


def in_place(found: dict) -> bool:
    paths = {name: [os.path.normcase(path) for path in found[name]] for name in ("pinned", "wanted")}
    return paths["pinned"][: len(paths["wanted"])] == paths["wanted"]


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action not in ("apply", "plan"):
        sys.exit("usage: windows-quick-access.py apply|plan")
    found = state()
    if in_place(found):
        return
    if action == "plan":
        print("pinned now:", *found["pinned"], sep="\n  ")
        sys.exit(1)
    powershell(LIST + RESOLVE + PIN)
    if not in_place(state()):
        sys.exit("the Explorer did not keep the order, pinned before: " + ", ".join(found["pinned"]))


if __name__ == "__main__":
    main()
