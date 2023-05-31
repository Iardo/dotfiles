#!/usr/bin/env python3

# Moves every program of the start menu to its top level and takes out what is not a program.
# Names lose their version and architecture.
# Also sets the pins of config/app/start-menu/pins.json and all apps as a list, Windows reads them at the next login.
# `plan` shows what differs and fails when there is something, `apply` fixes it, what is taken out goes to a backup folder.

import ctypes
import filecmp
import os
import re
import shutil
import stat
import subprocess
import sys
import time
import winreg
from pathlib import Path

PROGRAMS = "Microsoft/Windows/Start Menu/Programs"
ROOTS = (Path(os.environ["ProgramData"]) / PROGRAMS, Path(os.environ["APPDATA"]) / PROGRAMS)
BACKUP = Path.home() / ".local/share/dotfiles/start-menu-backup"

REPO = Path(__file__).resolve().parents[2]
REGISTER = REPO / "static" / "registers" / "start-menu-layout-enable.reg"
PINS = REPO / "config" / "app" / "start-menu" / "pins.json"
# The path the register names, a folder that does not depend on the user nor on where the repository is.
INSTALLED = Path(os.environ["ProgramData"]) / "dotfiles" / "start-pins.json"
POLICY = r"SOFTWARE\Policies\Microsoft\Windows\Explorer"
START = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Start"
# The values of the register.
VALUES = (
    (winreg.HKEY_LOCAL_MACHINE, POLICY, "ConfigureStartPins", 1),
    (winreg.HKEY_LOCAL_MACHINE, POLICY, "ConfigureStartPinsJSON", str(INSTALLED)),
    (winreg.HKEY_CURRENT_USER, START, "AllAppsViewMode", 2),
)

# The folders of Windows stay as they are.
SYSTEM = ("Accessibility", "Accessories", "Administrative Tools", "Maintenance", "Startup", "System Tools", "Windows PowerShell")

JUNK_NAME = re.compile(
    r"uninstall|desinstalar|manual|documentation|\bdocs\b|\bhelp\b|read ?me|what is new|release notes|web ?site|"
    r"home ?page|\bfaqs?\b|\bwiki\b|support cent|\bsample\b|tools for .* apps|maintenance tool|config file|"
    r"software development kit$",
    re.IGNORECASE,
)
JUNK_TARGET = re.compile(r"(\\unins[^\\]*\.exe|\\uninstall\.exe|\\msiexec\.exe|\.(chm|html?|ini|msi|pdf|txt|url))$", re.IGNORECASE)

# Tools with one program for each architecture keep their full names.
FULL_NAME = ("Visual Studio - ", "Windows Kits - ")


def clean(name: str) -> str:
    """The name of a shortcut without its version and architecture."""
    if name.startswith(FULL_NAME):
        return name
    name = re.sub(r"\s*\((x64|x86|64-bit|32-bit)\)|\s+(x64|x86)(?=\.lnk$)", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\s*\(\d+(\.\d+)+\)|[\s-]+\d+(\.\d+)+(?=\)|\.lnk$)|\s+\d+(?=\.lnk$)", "", name)
    # "Python - IDLE (Python)" says Python twice.
    return re.sub(r"^(.+?) - (.+) \(\1\)\.lnk$", r"\1 - \2.lnk", name)


def targets(root: Path) -> dict:
    """The target of every shortcut of a root, asked to Windows."""
    command = (
        "[Console]::OutputEncoding = [Text.Encoding]::UTF8; $shell = New-Object -ComObject WScript.Shell; "
        "Get-ChildItem $env:MENU_ROOT -Recurse -Filter *.lnk | "
        "ForEach-Object { $_.FullName + '|' + $shell.CreateShortcut($_.FullName).TargetPath }"
    )
    output = subprocess.run(
        ["powershell", "-NoProfile", "-Command", command],
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "MENU_ROOT": str(root)},
        check=True,
    ).stdout
    return {Path(path): target for path, _, target in (line.partition("|") for line in output.splitlines())}


def is_program(path: Path, target: str) -> bool:
    return path.suffix.lower() == ".lnk" and not JUNK_NAME.search(path.stem) and not JUNK_TARGET.search(target)


def plan() -> list:
    """Pairs of a file and its new path, which is None when it goes to the backup."""
    moves, taken = [], set()
    for root in ROOTS:
        found = targets(root)
        taken.update(path.name.lower() for path in root.glob("*.lnk"))
        for folder in sorted(path for path in root.iterdir() if path.is_dir() and path.name not in SYSTEM):
            files = sorted(path for path in folder.rglob("*") if path.is_file())
            programs = [path for path in files if is_program(path, found.get(path, ""))]
            # Without its version, so the name does not change with an upgrade.
            prefix = re.sub(r"[\s\d.]+$", "", folder.name)
            for path in files:
                if path not in programs:
                    moves.append((path, None))
                    continue
                name = path.name
                if len(programs) > 1 and not name.lower().startswith(prefix.lower()):
                    name = f"{prefix} - {name}"
                name = clean(name)
                moves.append((path, None if name.lower() in taken else root / name))
                taken.add(name.lower())
        for path in sorted(root.glob("*.lnk")):
            name = clean(path.name)
            if name != path.name and name.lower() not in taken:
                moves.append((path, root / name))
                taken.add(name.lower())
    return moves


def apply(moves: list) -> None:
    backup = BACKUP / time.strftime("%Y%m%d%H%M%S")
    for path, new in moves:
        root = next(root for root in ROOTS if path.is_relative_to(root))
        if new is None:
            new = backup / root.parts[-6].strip(":\\") / path.relative_to(root)
            new.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(path, new)
    for root in ROOTS:
        for folder in sorted(root.rglob("*"), reverse=True):
            inside = folder.relative_to(root).parts[0]
            if folder.is_dir() and inside not in SYSTEM and not any(folder.iterdir()):
                # A folder with a desktop.ini is read-only, which stops its removal.
                folder.chmod(stat.S_IWRITE)
                folder.rmdir()


def read_value(hive: int, key: str, name: str):
    try:
        with winreg.OpenKey(hive, key) as handle:
            return winreg.QueryValueEx(handle, name)[0]
    except OSError:
        return None


def differences() -> list:
    """What of the pins and the view is not set."""
    found = [f"{name} is not {value}" for hive, key, name, value in VALUES if read_value(hive, key, name) != value]
    if not INSTALLED.exists() or not filecmp.cmp(PINS, INSTALLED, shallow=False):
        found.append("the pins are not the ones of pins.json")
    return found


def set_layout() -> None:
    INSTALLED.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PINS, INSTALLED)
    subprocess.run(["reg", "import", str(REGISTER)], check=True)


def elevate() -> None:
    """Runs `apply` again with administrator rights and waits for it."""
    script = (
        "$ErrorActionPreference = 'Stop'; $p = Start-Process -FilePath $env:MENU_PYTHON "
        "-ArgumentList $env:MENU_ARGUMENTS -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
    )
    environment = {**os.environ, "MENU_PYTHON": sys.executable, "MENU_ARGUMENTS": f'"{os.path.abspath(__file__)}" apply'}
    subprocess.run(["powershell", "-NoProfile", "-Command", script], env=environment, check=True)


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action not in ("apply", "plan"):
        sys.exit("usage: windows-start-menu.py apply|plan")
    moves, settings = plan(), differences()
    if action == "plan":
        for path, new in moves:
            print(f"{'out ' if new is None else 'move'}  {path.parent.name}/{path.name}" + (f"  ->  {new.name}" if new else ""))
        for line in settings:
            print(line)
        sys.exit(1 if moves or settings else 0)
    # The menu of all users and the policy need an administrator.
    if (settings or any(path.is_relative_to(ROOTS[0]) for path, _ in moves)) and not ctypes.windll.shell32.IsUserAnAdmin():
        elevate()
        return
    apply(moves)
    if settings:
        set_layout()


if __name__ == "__main__":
    main()
