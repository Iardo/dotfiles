"""Win+<number> goes to a virtual desktop and Win+Shift+<number> moves the window there, running it again stops it."""

import ctypes
import threading
from ctypes import wintypes
from pathlib import Path

ERROR_ALREADY_EXISTS = 183
EVENT_MODIFY_STATE = 0x2
# Resolved: the library is in the repository, next to this script, not next to the link to it.
FILE_LIBRARY = Path(__file__).resolve().parent / "VirtualDesktopAccessor.dll"
INFINITE = 0xFFFFFFFF
KEYEVENTF_KEYUP = 0x2
NAME_EVENT_STOP = "dotfiles-desktops-stop"
NAME_MUTEX = "dotfiles-desktops"
VK_0 = 0x30
VK_9 = 0x39
VK_CONTROL = 0x11
VK_LWIN = 0x5B
VK_MENU = 0x12
VK_NONE = 0xE8
VK_RWIN = 0x5C
VK_SHIFT = 0x10
WH_KEYBOARD_LL = 13
WM_APP = 0x8000
WM_KEYDOWN = 0x100
WM_QUIT = 0x12
WM_SYSKEYDOWN = 0x104

HOOK = ctypes.WINFUNCTYPE(wintypes.LPARAM, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateEventW.restype = wintypes.HANDLE
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.OpenEventW.restype = wintypes.HANDLE
kernel32.SetEvent.argtypes = [wintypes.HANDLE]
kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
user32 = ctypes.WinDLL("user32")
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = wintypes.LPARAM
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOK, wintypes.HMODULE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK

thread_main = 0


def load_library() -> ctypes.CDLL:
    library = ctypes.CDLL(str(FILE_LIBRARY))
    library.MoveWindowToDesktopNumber.argtypes = [wintypes.HWND, ctypes.c_int]
    return library


def show(library: ctypes.CDLL, index: int, move: bool) -> None:
    """Desktops are created up to the one asked for, Windows has no fixed ten."""
    while library.GetDesktopCount() <= index:
        library.CreateDesktop()
    if move:
        library.MoveWindowToDesktopNumber(user32.GetForegroundWindow(), index)
    else:
        library.GoToDesktopNumber(index)


def _pressed(key: int) -> bool:
    return bool(user32.GetAsyncKeyState(key) & 0x8000)


@HOOK
def on_key(code: int, message: int, data: int) -> int:
    if code == 0 and message in (WM_KEYDOWN, WM_SYSKEYDOWN):
        # The key code is the first field of what Windows points to.
        key = wintypes.DWORD.from_address(data).value
        if (
            VK_0 <= key <= VK_9
            and (_pressed(VK_LWIN) or _pressed(VK_RWIN))
            and not _pressed(VK_CONTROL)
            and not _pressed(VK_MENU)
        ):
            # Without another key in between, releasing Win would open the start menu.
            user32.keybd_event(VK_NONE, 0, 0, 0)
            user32.keybd_event(VK_NONE, 0, KEYEVENTF_KEYUP, 0)
            # 0 is the tenth desktop. Windows refuses the call from inside the hook, so the loop makes it.
            index = (key - VK_0 - 1) % 10
            user32.PostThreadMessageW(thread_main, WM_APP, index, _pressed(VK_SHIFT))
            return 1
    return user32.CallNextHookEx(None, code, message, data)


def wait_stop(event: int) -> None:
    kernel32.WaitForSingleObject(event, INFINITE)
    user32.PostThreadMessageW(thread_main, WM_QUIT, 0, 0)


def main() -> None:
    global thread_main
    kernel32.CreateMutexW(None, False, NAME_MUTEX)
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        kernel32.SetEvent(kernel32.OpenEventW(EVENT_MODIFY_STATE, False, NAME_EVENT_STOP))
        return
    library = load_library()
    thread_main = kernel32.GetCurrentThreadId()
    event = kernel32.CreateEventW(None, False, False, NAME_EVENT_STOP)
    threading.Thread(target=wait_stop, args=(event,), daemon=True).start()
    user32.SetWindowsHookExW(WH_KEYBOARD_LL, on_key, kernel32.GetModuleHandleW(None), 0)
    # Windows calls the hook while this waits for messages.
    message = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
        if message.message == WM_APP:
            show(library, message.wParam, bool(message.lParam))


if __name__ == "__main__":
    main()
