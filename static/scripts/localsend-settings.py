#!/usr/bin/env python3

# Writes the keys of config/app/localsend/settings.json in the settings of LocalSend.
# That file also keeps the private key of the machine and the history of what it received,
# so it is never copied here or linked to the repository.
# `plan` shows what differs and fails when there is something, `apply` fixes it.

import json
import os
import subprocess
import sys
from pathlib import Path

WANTED = Path(__file__).resolve().parents[2] / "config" / "app" / "localsend" / "settings.json"
if os.name == "nt":
    SETTINGS = Path(os.environ.get("APPDATA", "")) / "LocalSend" / "settings.json"
    CLOSE = ["taskkill", "/f", "/im", "localsend_app.exe"]
else:
    SETTINGS = Path.home() / ".local" / "share" / "org.localsend.localsend_app" / "shared_preferences.json"
    CLOSE = ["pkill", "-x", "localsend_app"]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def differences() -> list:
    current = load(SETTINGS)
    return [f"{key} is not {value}" for key, value in load(WANTED).items() if current.get(key) != value]


def apply():
    # It keeps its settings in memory and writes all of them back, so it is closed first.
    subprocess.run(CLOSE, check=False, capture_output=True)
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps({**load(SETTINGS), **load(WANTED)}), encoding="utf-8")


def main():
    if sys.argv[1:] not in (["plan"], ["apply"]):
        sys.exit("usage: localsend-settings.py plan|apply")
    if sys.argv[1] == "apply":
        apply()
    found = differences()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
