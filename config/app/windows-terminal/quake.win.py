"""The quake window, `start` opens it hidden, `reload` opens a new zellij session and `hold` keeps it open and in place."""

import ctypes
import subprocess
import sys
import time
from ctypes import wintypes

CLASS_TERMINAL = "CASCADIA_HOSTING_WINDOW_CLASS"
SESSION = "quake"

DWMWA_EXTENDED_FRAME_BOUNDS = 9
ERROR_ALREADY_EXISTS = 183
MONITOR_DEFAULTTONEAREST = 2
SW_MINIMIZE = 6
SW_SHOWNOACTIVATE = 4
VK_LBUTTON = 1


class MonitorInfo(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("screen", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]


class Placement(ctypes.Structure):
    _fields_ = [
        ("length", wintypes.UINT),
        ("flags", wintypes.UINT),
        ("show", wintypes.UINT),
        ("minimized", wintypes.POINT),
        ("maximized", wintypes.POINT),
        ("normal", wintypes.RECT),
    ]


def reload() -> None:
    subprocess.run(
        ["zellij", "delete-session", SESSION, "--force"],
        capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    # The old window needs a moment to close before the new one takes its name.
    time.sleep(1)
    subprocess.Popen(["wt", "-w", "_quake", "-p", SESSION])


def start() -> None:
    """Opens the window at login and hides it, the key of Windows Terminal shows it."""
    user32 = ctypes.windll.user32
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    if _find(user32):
        return
    subprocess.Popen(["wt", "-w", "_quake", "-p", SESSION])
    window = 0
    # Login can be slow, a minute is plenty.
    for _ in range(200):
        time.sleep(0.3)
        window = _find(user32)
        if window:
            break
    if not window:
        return
    # It is placed once it stops sliding down, so it is shown with its size the first time.
    time.sleep(1)
    outer = wintypes.RECT()
    user32.GetWindowRect(window, ctypes.byref(outer))
    _place(user32, window, outer)
    user32.ShowWindow(window, SW_MINIMIZE)


def hold() -> None:
    """
    Puts the window back at the top of its monitor, at full width, after it is moved or snapped.
    The key is of Windows Terminal and only works while it runs, so it is opened again after it is closed.
    """
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW(None, False, "dotfiles-quake-hold")
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        return
    user32 = ctypes.windll.user32
    # Without it, Windows scales the positions.
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    before = None
    opened = False
    while True:
        time.sleep(0.3)
        window = _find(user32)
        # Only after it was seen, at login `start` is the one that opens it.
        if opened and not window and not user32.FindWindowW(CLASS_TERMINAL, None):
            start()
        opened = opened or bool(window)
        if not window or user32.IsIconic(window) or user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000:
            before = None
            continue
        outer = wintypes.RECT()
        user32.GetWindowRect(window, ctypes.byref(outer))
        now = (outer.left, outer.top, outer.right, outer.bottom)
        # A window still moving is left alone, like while it slides down.
        if now == before:
            _place(user32, window, outer)
        before = now


def _find(user32) -> int:
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def check(window, _):
        name, title = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(window, name, 256)
        user32.GetWindowTextW(window, title, 256)
        # zellij starts the title with the name of its session, alone when the pane has no other title.
        if name.value == CLASS_TERMINAL and (title.value == SESSION or title.value.startswith(f"{SESSION} | ")):
            found.append(window)
        return True

    user32.EnumWindows(check, 0)
    return found[0] if found else 0


def _place(user32, window: int, outer: wintypes.RECT) -> None:
    visible = wintypes.RECT()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(window), DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(visible), ctypes.sizeof(visible)
    )
    info = MonitorInfo(size=ctypes.sizeof(MonitorInfo))
    user32.GetMonitorInfoW(user32.MonitorFromWindow(window, MONITOR_DEFAULTTONEAREST), ctypes.byref(info))
    work = info.work
    # The same height as in the i3 config.
    wanted = (work.left, work.top, work.right, work.top + (work.bottom - work.top) * 75 // 100)
    current = (visible.left, visible.top, visible.right, visible.bottom)
    if all(abs(a - b) <= 2 for a, b in zip(wanted, current)):
        return
    # The window has invisible borders around what is seen.
    left = wanted[0] - (visible.left - outer.left)
    top = wanted[1] - (visible.top - outer.top)
    right = wanted[2] + (outer.right - visible.right)
    bottom = wanted[3] + (outer.bottom - visible.bottom)
    # Unlike SetWindowPos, this is also remembered, so the next time it is shown it opens with this size.
    placement = Placement(length=ctypes.sizeof(Placement))
    user32.GetWindowPlacement(window, ctypes.byref(placement))
    placement.show = SW_SHOWNOACTIVATE
    # Its positions start at the work area and not at the screen.
    x, y = info.work.left - info.screen.left, info.work.top - info.screen.top
    placement.normal = wintypes.RECT(left - x, top - y, right - x, bottom - y)
    user32.SetWindowPlacement(window, ctypes.byref(placement))

if __name__ == "__main__":
    {"hold": hold, "reload": reload, "start": start}[sys.argv[1]]()
