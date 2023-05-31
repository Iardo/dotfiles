"""
Restores every window right after it is minimized, so no workspace looks empty when it is not, like in i3.
komorebi.ahk starts it, a window of a program that runs as administrator cannot be restored from here.
"""

import ctypes
import threading
from ctypes import wintypes

# AutoHotkey minimizes its own window at start, right before it hides it.
CLASS_AUTOHOTKEY = "AutoHotkey"
CLASS_TERMINAL = "CASCADIA_HOSTING_WINDOW_CLASS"
ERROR_ALREADY_EXISTS = 183
EVENT_SYSTEM_MINIMIZESTART = 0x16
OBJID_WINDOW = 0
# The quake console hides by minimizing, see config/app/windows-terminal/quake.win.py.
QUAKE = "quake"
SW_RESTORE = 9
# A window that goes to the tray is hidden right after it is minimized, this waits for it.
DELAY_RESTORE = 0.2

EVENT = ctypes.WINFUNCTYPE(
    None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND, wintypes.LONG, wintypes.LONG, wintypes.DWORD, wintypes.DWORD
)
WINDOW = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32")
user32.SetWinEventHook.argtypes = [
    wintypes.DWORD, wintypes.DWORD, wintypes.HMODULE, EVENT, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD
]
user32.SetWinEventHook.restype = wintypes.HANDLE


def _is_skipped(window: int) -> bool:
    name, title = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(window, name, 256)
    user32.GetWindowTextW(window, title, 256)
    if name.value == CLASS_AUTOHOTKEY:
        return True
    return name.value == CLASS_TERMINAL and (title.value == QUAKE or title.value.startswith(f"{QUAKE} | "))


def restore(window: int) -> None:
    if user32.IsWindowVisible(window) and user32.IsIconic(window) and not _is_skipped(window):
        user32.ShowWindow(window, SW_RESTORE)


@EVENT
def on_minimize(hook, event, window, object_id, child_id, thread, time) -> None:
    if object_id == OBJID_WINDOW:
        threading.Timer(DELAY_RESTORE, restore, [window]).start()


@WINDOW
def on_window(window, _) -> bool:
    restore(window)
    return True


def main() -> None:
    kernel32.CreateMutexW(None, False, "dotfiles-restore")
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        return
    user32.SetWinEventHook(EVENT_SYSTEM_MINIMIZESTART, EVENT_SYSTEM_MINIMIZESTART, None, on_minimize, 0, 0, 0)
    # The ones minimized before it started.
    user32.EnumWindows(on_window, 0)
    # Windows calls the hook while this waits for messages.
    message = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
        pass


if __name__ == "__main__":
    main()
