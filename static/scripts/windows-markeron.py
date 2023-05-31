#!/usr/bin/env python3

# Writes the keys of config/app/markeron/config.json in the settings of MarkerOn, which starts with Windows by them.
# MarkerOn replaces that file when it saves it, so it is not a link to the repository.
# `plan` shows what differs and fails when there is something, `apply` fixes it.

import json
import os
import subprocess
import sys
from pathlib import Path

WANTED = Path(__file__).resolve().parents[2] / "config" / "app" / "markeron" / "config.json"
SETTINGS = Path(os.environ.get("APPDATA", "")) / "com.markeron.app" / "config.json"
PROGRAM = Path(os.environ.get("LOCALAPPDATA", "")) / "MarkerOn" / "markeron.exe"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def differences() -> list:
    current = load(SETTINGS)
    return [
        f"{section}.{key} is not {value}"
        for section, values in load(WANTED).items()
        for key, value in values.items()
        if current.get(section, {}).get(key) != value
    ]


def apply():
    # It keeps its settings in memory, so it is closed first.
    subprocess.run(["taskkill", "/f", "/im", PROGRAM.name], check=False, capture_output=True)
    merged = load(SETTINGS)
    for section, values in load(WANTED).items():
        merged[section] = {**merged.get(section, {}), **values}
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    # It registers its start with Windows when it opens, only as an icon in the tray.
    subprocess.Popen([str(PROGRAM)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    if sys.argv[1:] not in (["plan"], ["apply"]):
        sys.exit("usage: windows-markeron.py plan|apply")
    if sys.argv[1] == "apply":
        apply()
    found = differences()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
