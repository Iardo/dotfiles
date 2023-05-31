"""Makes Win+Shift+S take the screenshot with Flameshot while it runs, else Windows keeps the key."""

import ctypes
import threading
from ctypes import wintypes

# The same delay as in the i3 config, to open a context menu before the capture.
DELAY_CAPTURE = 1.0
ERROR_ALREADY_EXISTS = 183
KEYEVENTF_KEYUP = 0x2
PROCESS_NAME = "flameshot.exe"
TH32CS_SNAPPROCESS = 0x2
VK_CONTROL = 0x11
VK_LSHIFT = 0xA0
VK_LWIN = 0x5B
VK_MENU = 0x12
VK_NONE = 0xE8
VK_PRINT_SCREEN = 0x2C
VK_RSHIFT = 0xA1
VK_RWIN = 0x5C
VK_S = 0x53
VK_SHIFT = 0x10
WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x100
WM_SYSKEYDOWN = 0x104

HOOK = ctypes.WINFUNCTYPE(wintypes.LPARAM, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
user32 = ctypes.WinDLL("user32")
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = wintypes.LPARAM
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOK, wintypes.HMODULE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK

pending = None


class Process(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("usage", wintypes.DWORD),
        ("id", wintypes.DWORD),
        ("heap", ctypes.c_size_t),
        ("module", wintypes.DWORD),
        ("threads", wintypes.DWORD),
        ("parent", wintypes.DWORD),
        ("priority", wintypes.LONG),
        ("flags", wintypes.DWORD),
        ("name", wintypes.WCHAR * 260),
    ]


def is_running() -> bool:
    snapshot = wintypes.HANDLE(kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0))
    process = Process(size=ctypes.sizeof(Process))
    running = False
    found = kernel32.Process32FirstW(snapshot, ctypes.byref(process))
    while found and not running:
        running = process.name.lower() == PROCESS_NAME
        found = kernel32.Process32NextW(snapshot, ctypes.byref(process))
    kernel32.CloseHandle(snapshot)
    return running


def _press(key: int) -> None:
    user32.keybd_event(key, 0, 0, 0)
    _release(key)


def _release(key: int) -> None:
    user32.keybd_event(key, 0, KEYEVENTF_KEYUP, 0)


def capture() -> None:
    """Presses Print Screen, the key of Flameshot, its program takes no `gui` argument on Windows."""
    # Its key only counts with no other key held.
    for key in (VK_LSHIFT, VK_RSHIFT, VK_LWIN, VK_RWIN):
        if _pressed(key):
            _release(key)
    _press(VK_PRINT_SCREEN)


def schedule_capture() -> None:
    global pending
    # Without another key in between, releasing Win would open the start menu.
    _press(VK_NONE)
    # A held key repeats, one capture is enough.
    if pending is None or not pending.is_alive():
        pending = threading.Timer(DELAY_CAPTURE, capture)
        pending.start()


def _pressed(key: int) -> bool:
    return bool(user32.GetAsyncKeyState(key) & 0x8000)


@HOOK
def on_key(code: int, message: int, data: int) -> int:
    # The key code is the first field of what Windows points to.
    if (
        code == 0
        and message in (WM_KEYDOWN, WM_SYSKEYDOWN)
        and wintypes.DWORD.from_address(data).value == VK_S
        and (_pressed(VK_LWIN) or _pressed(VK_RWIN))
        and _pressed(VK_SHIFT)
        and not _pressed(VK_CONTROL)
        and not _pressed(VK_MENU)
    ):
        if is_running():
            schedule_capture()
            return 1
    return user32.CallNextHookEx(None, code, message, data)


def main() -> None:
    kernel32.CreateMutexW(None, False, "dotfiles-flameshot-hotkey")
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        return
    user32.SetWindowsHookExW(WH_KEYBOARD_LL, on_key, kernel32.GetModuleHandleW(None), 0)
    # Windows calls the hook while this waits for messages.
    message = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
        pass


if __name__ == "__main__":
    main()
