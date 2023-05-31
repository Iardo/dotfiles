"""
Sends Libre Hardware Monitor the double click of its tray icon.
It runs as administrator, so Windows drops the clicks of the bar, a scheduled task runs this with the same rights.
"""

import ctypes
import subprocess
from ctypes import wintypes

PROCESS_NAME = "LibreHardwareMonitor.exe"
WM_LBUTTONDBLCLK = 0x203
# The message of the tray icons of .NET, WM_USER + 1024.
WM_TRAY = 0x800

CALLBACK = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32 = ctypes.WinDLL("user32")


def process_ids() -> set:
    output = subprocess.run(
        ["tasklist", "/FI", f"IMAGENAME eq {PROCESS_NAME}", "/FO", "CSV", "/NH"],
        capture_output=True,
        text=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=True,
    ).stdout
    return {int(line.split('","')[1]) for line in output.splitlines() if line.startswith('"')}


def main() -> None:
    ids = process_ids()

    @CALLBACK
    def click(window, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(window, ctypes.byref(owner))
        # Only the window of the icon answers this message.
        if owner.value in ids:
            user32.PostMessageW(window, WM_TRAY, 0, WM_LBUTTONDBLCLK)
        return True

    user32.EnumWindows(click, 0)


if __name__ == "__main__":
    main()
