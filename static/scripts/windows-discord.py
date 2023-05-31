#!/usr/bin/env python3

# Writes the keys of config/app/discord/settings.json in the settings of Discord, takes it out of the start of
# Windows and makes its shortcuts open it minimized, START_MINIMIZED only counts for the start of Windows.
# Discord rewrites that file with the place of its window, so it is not a link to the repository.
# The rest of its settings goes with the account, its folder keeps the login and is never copied here.
# `plan` shows what differs and fails when there is something, `apply` fixes it.

import json
import os
import subprocess
import sys
import winreg
from pathlib import Path

WANTED = Path(__file__).resolve().parents[2] / "config" / "app" / "discord" / "settings.json"
SETTINGS = Path(os.environ.get("APPDATA", "")) / "discord" / "settings.json"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
ARGUMENTS = '--processStart Discord.exe --process-start-args "--start-minimized"'
# Its installer leaves one in the start menu and one on the desktop.
SHORTCUTS = (
    "$sh = New-Object -ComObject WScript.Shell; "
    "Get-ChildItem ([Environment]::GetFolderPath('Programs')), ([Environment]::GetFolderPath('Desktop')) "
    "-Recurse -Filter Discord.lnk -ErrorAction SilentlyContinue | ForEach-Object { $link = $sh.CreateShortcut($_.FullName); "
)


def shortcuts(action: str) -> str:
    command = ["powershell", "-NoProfile", "-Command", SHORTCUTS + action + " }"]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def starts_with_windows() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            winreg.QueryValueEx(key, "Discord")
        return True
    except OSError:
        return False


def differences() -> list:
    current = load(SETTINGS)
    found = [f"{key} is not {value}" for key, value in load(WANTED).items() if current.get(key) != value]
    if starts_with_windows():
        found.append("Discord starts with Windows")
    found += [f"{path} does not open it minimized" for path in shortcuts(
        f"if ($link.Arguments -cne '{ARGUMENTS}') {{ $_.FullName }}").splitlines()]
    return found


def apply():
    # It writes its settings when it closes, so it is closed first.
    subprocess.run(["taskkill", "/f", "/im", "Discord.exe"], check=False, capture_output=True)
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps({**load(SETTINGS), **load(WANTED)}, indent=2), encoding="utf-8")
    if starts_with_windows():
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, "Discord")
    shortcuts(f"$link.Arguments = '{ARGUMENTS}'; $link.Save()")


def main():
    if sys.argv[1:] not in (["plan"], ["apply"]):
        sys.exit("usage: windows-discord.py plan|apply")
    if sys.argv[1] == "apply":
        apply()
    found = differences()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
