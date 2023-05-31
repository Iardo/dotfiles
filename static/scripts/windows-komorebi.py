#!/usr/bin/env python3

# Downloads the rules of komorebi for each app, in applications.json, and takes out the ones of DROPPED.
# komorebi.json cannot undo them, a `manage` rule wins over any `ignore_rules` of it.
# `plan` shows what differs and fails when there is something, `apply` fixes it.

import json
import os
import subprocess
import sys
from pathlib import Path

RULES = Path.home() / "applications.json"
KOMOREBIC = Path(os.environ.get("ProgramFiles", "")) / "komorebi" / "bin" / "komorebic.exe"
# GOG Galaxy: every window of it is forced to be managed, its folder dialog shows no folders and its hidden
# windows take a place on the screen.
DROPPED = {"GOG Galaxy": "manage"}


def differences() -> list:
    if not RULES.exists():
        return [f"{RULES} is missing"]
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    return [f"{app} has `{kind}` rules" for app, kind in DROPPED.items() if kind in rules.get(app, {})]


def apply():
    if not RULES.exists():
        subprocess.run([KOMOREBIC, "fetch-asc"], check=True)
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    for app, kind in DROPPED.items():
        rules.get(app, {}).pop(kind, None)
    RULES.write_text(json.dumps(rules, indent=2), encoding="utf-8")


def main():
    if sys.argv[1:] not in (["plan"], ["apply"]):
        sys.exit("usage: windows-komorebi.py plan|apply")
    if sys.argv[1] == "apply":
        apply()
    found = differences()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
