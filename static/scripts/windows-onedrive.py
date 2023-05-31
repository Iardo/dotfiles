#!/usr/bin/env python3
"""
Gives back what OneDrive took: the user folders of Windows, its variables and the files in its folder.
Nothing is overwritten, what has a different file with the same name stays in OneDrive and is listed.
"""

import argparse
import filecmp
import os
import shutil
import stat
import sys
import winreg
from pathlib import Path

HOME = Path(os.environ["USERPROFILE"])
DRIVE = HOME / "OneDrive"

KEY_FOLDERS = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
KEY_FOLDERS_CACHE = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders"
KEY_UNINSTALL = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
VARIABLES = ("OneDrive", "OneDriveCommercial", "OneDriveConsumer")
# The value of each user folder and its name under the user folder.
FOLDERS = {
    "Desktop": "Desktop",
    "Personal": "Documents",
    "My Pictures": "Pictures",
    "My Music": "Music",
    "My Video": "Videos",
    "{F42EE2D3-909F-4907-8871-4C22FC0BF756}": "Documents",
    "{0DDD015D-B06C-45D5-8C4C-F59713854639}": "Pictures",
}
# Files that are only in the cloud, their content is not on this machine.
ATTRIBUTES_CLOUD = 0x1000 | 0x400000


def read(key: str, name: str) -> str:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
            return winreg.QueryValueEx(handle, name)[0]
    except FileNotFoundError:
        return ""


def in_drive(value: str) -> bool:
    return bool(value) and Path(os.path.expandvars(value)).is_relative_to(DRIVE)


def registry(apply: bool) -> list:
    changes = []
    for name, folder in FOLDERS.items():
        for key, kind, value in (
            (KEY_FOLDERS, winreg.REG_EXPAND_SZ, rf"%USERPROFILE%\{folder}"),
            (KEY_FOLDERS_CACHE, winreg.REG_SZ, str(HOME / folder)),
        ):
            if not in_drive(read(key, name)):
                continue
            changes.append(f"{name} goes to {HOME / folder}")
            if apply:
                (HOME / folder).mkdir(exist_ok=True)
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
                    winreg.SetValueEx(handle, name, 0, kind, value)
    for name in VARIABLES:
        if not read("Environment", name):
            continue
        changes.append(f"the variable {name} is removed")
        if apply:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as handle:
                winreg.DeleteValue(handle, name)
    return changes


def installed_programs() -> set:
    """The folders of the programs installed inside OneDrive, moving one breaks it, it is installed again instead."""
    folders = set()
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                root = winreg.OpenKey(hive, KEY_UNINSTALL, 0, winreg.KEY_READ | view)
            except FileNotFoundError:
                continue
            with root:
                for index in range(winreg.QueryInfoKey(root)[0]):
                    with winreg.OpenKey(root, winreg.EnumKey(root, index), 0, winreg.KEY_READ | view) as program:
                        try:
                            location = winreg.QueryValueEx(program, "InstallLocation")[0].strip('"')
                        except FileNotFoundError:
                            continue
                    if in_drive(location):
                        folders.add(Path(location))
    return folders


def only_in_cloud(path: Path) -> bool:
    return bool(path.lstat().st_file_attributes & ATTRIBUTES_CLOUD)


def movable_whole(path: Path, programs: set) -> bool:
    inside = [path, *path.rglob("*")] if path.is_dir() else [path]
    return not any(item in programs or (item.is_file() and only_in_cloud(item)) for item in inside)


def writable(function, path: str, error: BaseException) -> None:
    """Windows marks a folder with a desktop.ini as read-only, which stops its removal."""
    os.chmod(path, stat.S_IWRITE)
    function(path)


def move(source: Path, target: Path, programs: set, apply: bool, moved: list, kept: list) -> None:
    for item in sorted(source.iterdir()):
        if item.name.lower() == "desktop.ini":
            continue
        dest = target / item.name
        if item in programs:
            kept.append(f"{item} is an installed program, uninstall it and apply again")
        elif not dest.exists() and movable_whole(item, programs):
            moved.append(f"{item} goes to {target}")
            if apply:
                target.mkdir(parents=True, exist_ok=True)
                shutil.move(item, dest)
        elif item.is_dir() and (dest.is_dir() or not dest.exists()):
            move(item, dest, programs, apply, moved, kept)
        elif only_in_cloud(item):
            kept.append(f"{item} is only in the cloud, download it from onedrive.com")
        elif filecmp.cmp(item, dest, shallow=False):
            moved.append(f"{item} is already in {target}")
            if apply:
                item.unlink()
        else:
            kept.append(f"{item} differs from {dest}")
    if apply and all(item.name.lower() == "desktop.ini" for item in source.iterdir()):
        shutil.rmtree(source, onexc=writable)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "apply"), help="plan fails when there is something to give back")
    apply = parser.parse_args().command == "apply"

    changes, kept = registry(apply), []
    programs = installed_programs()
    for folder in dict.fromkeys(FOLDERS.values()):
        if (DRIVE / folder).is_dir():
            move(DRIVE / folder, HOME / folder, programs, apply, changes, kept)

    for line in changes + [f"kept: {line}" for line in kept]:
        print(line)
    return 1 if changes and not apply else 0


if __name__ == "__main__":
    sys.exit(main())
