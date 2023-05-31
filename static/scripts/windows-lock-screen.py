#!/usr/bin/env python3

# Leaves the lock screen with the wallpaper and the sign in: the values of lock-screen-clean-enable.reg and the
# image they name. `plan` shows what differs and fails when there is something, `apply` fixes it.

import filecmp
import os
import re
import shutil
import subprocess
import sys
import winreg
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REGISTER = REPO / "static" / "registers" / "lock-screen-clean-enable.reg"
IMAGE = REPO / "static" / "background" / "rogerio-toledo-6XyQTCtJ3Qs-unsplash.jpg"
# The path the register names, a folder that does not depend on the user nor on where the repository is.
INSTALLED = Path(os.environ.get("ProgramData", "C:/ProgramData")) / "dotfiles" / "lock-screen.jpg"
HIVES = {"HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER, "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE}


def wanted_values() -> list:
    """The values of the register file, as (hive, key, name, value)."""
    values, key = [], None
    for line in REGISTER.read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            key = line.strip("[]").split("\\", 1)
        elif match := re.fullmatch(r'"([\w-]+)"=(?:dword:(\w+)|"(.*)")', line):
            name, number, text = match.groups()
            value = int(number, 16) if number else text.replace("\\\\", "\\")
            values.append((HIVES[key[0]], key[1], name, value))
    return values


def read_value(hive: int, key: str, name: str):
    try:
        with winreg.OpenKey(hive, key) as handle:
            return winreg.QueryValueEx(handle, name)[0]
    except OSError:
        return None


def differences() -> list:
    found = [f"{name} is not {value}" for hive, key, name, value in wanted_values() if read_value(hive, key, name) != value]
    if not INSTALLED.exists() or not filecmp.cmp(IMAGE, INSTALLED, shallow=False):
        found.append("the lock screen image is not the wallpaper")
    return found


def main():
    if sys.argv[1:] not in (["plan"], ["apply"]):
        sys.exit("usage: windows-lock-screen.py plan|apply")
    if sys.argv[1] == "apply":
        INSTALLED.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(IMAGE, INSTALLED)
        subprocess.run(["reg", "import", str(REGISTER)], check=True)
    found = differences()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
