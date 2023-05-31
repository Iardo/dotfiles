#!/usr/bin/env python3

# Sets the taskbar: the values of taskbar-compact-enable.reg, the pinned icons of layout.xml, the icons of the
# tray of tray.json and auto hide, a bit of a binary value of the registry.
# Windows knows a tray icon once its program has shown it, the ones not seen yet are placed in a later apply.
# `plan` shows what differs and fails when there is something, `apply` fixes it.

import ctypes
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
import time
import winreg
from ctypes import wintypes
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REGISTER = REPO / "static" / "registers" / "taskbar-compact-enable.reg"
LAYOUT = REPO / "config" / "app" / "taskbar" / "layout.xml"
# The path StartLayoutFile names, a folder that does not depend on the user nor on where the repository is.
INSTALLED = Path(os.environ.get("ProgramData", "C:/ProgramData")) / "dotfiles" / "taskbar-layout.xml"
TRAY = REPO / "config" / "app" / "taskbar" / "tray.json"
ICONS = r"Control Panel\NotifyIconSettings"
RECTS = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StuckRects3"
HIVES = {"HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER, "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE}

AUTOHIDE = 1
QUERY_LIMITED = 0x1000


def process_name(window: int) -> str:
    pid, size = wintypes.DWORD(), wintypes.DWORD(1024)
    ctypes.windll.user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
    handle = ctypes.windll.kernel32.OpenProcess(QUERY_LIMITED, False, pid.value)
    path = ctypes.create_unicode_buffer(size.value)
    ctypes.windll.kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size))
    ctypes.windll.kernel32.CloseHandle(handle)
    return Path(path.value).name.lower()


def explorer_taskbar() -> int:
    """The taskbar of Explorer. Zebar makes a window with the same class, so the owner is checked."""
    find = ctypes.windll.user32.FindWindowExW
    find.restype = wintypes.HWND
    window = find(None, None, "Shell_TrayWnd", None)
    while window:
        if process_name(window) == "explorer.exe":
            return window
        window = find(None, wintypes.HWND(window), "Shell_TrayWnd", None)
    return 0


def rects_settings() -> bytearray:
    return bytearray(read_value(winreg.HKEY_CURRENT_USER, RECTS, "Settings"))


def wanted_values() -> list:
    """The values of the register file, as (hive, key, name, value)."""
    values, key = [], None
    for line in REGISTER.read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            key = line.strip("[]").split("\\", 1)
        elif match := re.fullmatch(r'"(\w+)"=(?:dword:(\w+)|"(.*)")', line):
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


def tray_icons() -> tuple:
    """The ids of the icons Windows knows in their order, and for each listed one its rank and wanted visibility."""
    saved = read_value(winreg.HKEY_CURRENT_USER, ICONS, "UIOrderList") or b""
    order = [int.from_bytes(saved[start:start + 8], "little") for start in range(0, len(saved), 8)]
    wanted = json.loads(TRAY.read_text(encoding="utf-8"))
    listed = {}
    for icon in order:
        key = f"{ICONS}\\{icon}"
        path = read_value(winreg.HKEY_CURRENT_USER, key, "ExecutablePath") or ""
        names = {path.rsplit("\\", 1)[-1].lower(), str(read_value(winreg.HKEY_CURRENT_USER, key, "IconGuid")).lower()}
        for rank, entry in enumerate(wanted):
            if entry["match"].lower() in names:
                listed[icon] = (rank, entry)
    return order, listed


def tray_differences() -> list:
    order, listed = tray_icons()
    found = [
        f"the tray icon of {entry['name']} is not {'shown' if entry['visible'] else 'hidden'}"
        for icon, (_, entry) in listed.items()
        if bool(read_value(winreg.HKEY_CURRENT_USER, f"{ICONS}\\{icon}", "IsPromoted")) != entry["visible"]
    ]
    ranks = [listed[icon][0] for icon in order if icon in listed]
    if ranks != sorted(ranks):
        found.append("the tray icons are not in the order of tray.json")
    return found


def sort_tray():
    order, listed = tray_icons()
    if not order:
        return
    for icon, (_, entry) in listed.items():
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{ICONS}\\{icon}", 0, winreg.KEY_SET_VALUE) as handle:
            winreg.SetValueEx(handle, "IsPromoted", 0, winreg.REG_DWORD, int(entry["visible"]))
    # The listed ones first, what else there is keeps its order after them.
    last = len(order)
    order.sort(key=lambda icon: listed[icon][0] if icon in listed else last)
    value = b"".join(icon.to_bytes(8, "little") for icon in order)
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ICONS, 0, winreg.KEY_SET_VALUE) as handle:
        winreg.SetValueEx(handle, "UIOrderList", 0, winreg.REG_BINARY, value)


def differences() -> list:
    found = [f"{name} is not {value}" for hive, key, name, value in wanted_values() if read_value(hive, key, name) != value]
    if not INSTALLED.exists() or not filecmp.cmp(LAYOUT, INSTALLED, shallow=False):
        found.append("the pinned icons are not the ones of layout.xml")
    if not rects_settings()[8] & AUTOHIDE:
        found.append("the taskbar does not hide itself")
    return found + tray_differences()


def hide_taskbar():
    settings = rects_settings()
    settings[8] |= AUTOHIDE
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RECTS, 0, winreg.KEY_WRITE) as handle:
        winreg.SetValueEx(handle, "Settings", 0, winreg.REG_BINARY, bytes(settings))


def restart_explorer():
    """Explorer reads all of this when it starts, stopped by force so it does not write over it."""
    subprocess.run(["powershell", "-NoProfile", "-Command", "Stop-Process -Name explorer -Force"], check=True)
    # Windows starts it again, without administrator rights, one is started here only when it does not.
    for attempt in range(60):
        time.sleep(0.5)
        if explorer_taskbar():
            return
        if attempt == 20:
            subprocess.Popen(["explorer.exe"])
    sys.exit("the taskbar did not come back, start explorer.exe")


def main():
    if sys.argv[1:] not in (["plan"], ["apply"]):
        sys.exit("usage: windows-taskbar.py plan|apply")
    if sys.argv[1] == "apply":
        INSTALLED.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(LAYOUT, INSTALLED)
        subprocess.run(["reg", "import", str(REGISTER)], check=True)
        hide_taskbar()
        sort_tray()
        restart_explorer()
    found = differences()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
