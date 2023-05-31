"""
The tabs of i3 over the space komorebi reserves for its stackbar,
whose tabs have a fixed width and a single background.
AutoHotkey starts it, it ends when komorebi stops.
"""

import ctypes
import json
import os
import subprocess
import threading
import tkinter
import tkinter.font
from ctypes import wintypes

# The client.* lines of the i3 config, as border, background and text.
COLORS_FOCUSED = ("#2ECC71", "#2ECC71", "#000000")
COLORS_INACTIVE = ("#8C8C8C", "#4C4C4C", "#FFFFFF")
COLORS_UNFOCUSED = ("#4C4C4C", "#222222", "#888888")
FONT_FAMILY = "Iosevka Custom"
# In pixels of the screen, like on Linux, whatever the scale of Windows is.
FONT_SIZE = 32
# The same as stackbar.height in komorebi.json.
HEIGHT = 48
NAME_PIPE = "dotfiles-tabbar"
TITLE = "tabbar"

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32")
kernel32.CreateNamedPipeW.restype = wintypes.HANDLE
kernel32.ConnectNamedPipe.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
kernel32.ReadFile.argtypes = [
    wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p
]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetAncestor.restype = wintypes.HWND


def komorebic(*args: str) -> str:
    program = os.path.join(os.environ["ProgramFiles"], "komorebi", "bin", "komorebic.exe")
    done = subprocess.run(
        [program, *args], capture_output=True, encoding="utf-8", creationflags=subprocess.CREATE_NO_WINDOW
    )
    return done.stdout


def title(window: int) -> str:
    text = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(wintypes.HWND(window), text, 256)
    return text.value


def frame(window: int) -> wintypes.RECT:
    """The visible area of a window, without the invisible borders."""
    rect = wintypes.RECT()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(window), 9, ctypes.byref(rect), ctypes.sizeof(rect))
    return rect


def stacks(state: dict) -> list[tuple[list[int], int]]:
    """The windows and the focused one of every stack on screen."""
    found = []
    for monitor in state["monitors"]["elements"]:
        workspace = monitor["workspaces"]["elements"][monitor["workspaces"]["focused"]]
        if workspace.get("monocle_container") or workspace.get("maximized_window"):
            continue
        for container in workspace["containers"]["elements"]:
            windows = [window["hwnd"] for window in container["windows"]["elements"]]
            if len(windows) > 1:
                found.append((windows, container["windows"]["focused"]))
    return found


class Bar:
    def __init__(self, root: tkinter.Tk, font: tkinter.font.Font) -> None:
        self.font = font
        self.windows: list[int] = []
        self.drawn: tuple = ()
        self.top = tkinter.Toplevel(root)
        self.top.title(TITLE)
        self.top.withdraw()
        self.top.overrideredirect(True)
        self.canvas = tkinter.Canvas(self.top, bg=COLORS_UNFOCUSED[1], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_click)
        self.top.update_idletasks()
        self.handle = user32.GetAncestor(self.top.winfo_id(), 2)
        # A click on a tab must not take the focus: WS_EX_NOACTIVATE and WS_EX_TOOLWINDOW.
        style = user32.GetWindowLongW(self.handle, -20)
        user32.SetWindowLongW(self.handle, -20, style | 0x08000000 | 0x80)

    def on_click(self, event) -> None:
        index = event.x * len(self.windows) // max(self.canvas.winfo_width(), 1)
        user32.SetForegroundWindow(self.windows[index])
        komorebic("focus-stack-window", str(index))

    def fit(self, text: str, width: int) -> str:
        if self.font.measure(text) <= width:
            return text
        while text and self.font.measure(f"{text}...") > width:
            text = text[:-1]
        return f"{text}..."

    def draw(self, windows: list[int], focused: int) -> None:
        self.windows = windows
        area = frame(windows[focused])
        width = area.right - area.left
        foreground = user32.GetForegroundWindow()
        names = [title(window) for window in windows]
        current = (tuple(windows), tuple(names), focused, foreground in windows, area.left, area.top, width)
        # Another window over the tabs, like the quake console, must not be covered.
        other = frame(foreground) if foreground and foreground not in windows else None
        # A window beside the stack can be as tall as the tabs, a few pixels of its edge do not count.
        beside = other and min(other.right, area.right) - max(other.left, area.left) < HEIGHT
        if other and not beside and other.top < area.top < other.bottom + HEIGHT and title(foreground) != TITLE:
            self.hide()
            return
        if current == self.drawn:
            return
        self.drawn = current
        self.top.geometry(f"{width}x{HEIGHT}+{area.left}+{area.top - HEIGHT}")
        self.top.deiconify()
        self.top.attributes("-topmost", True)
        self.canvas.delete("all")
        for index, name in enumerate(names):
            left, right = index * width // len(names), (index + 1) * width // len(names)
            colors = COLORS_UNFOCUSED
            if index == focused:
                colors = COLORS_FOCUSED if foreground in windows else COLORS_INACTIVE
            border, background, text = colors
            self.canvas.create_rectangle(left, 0, right - 1, HEIGHT - 1, fill=background, outline=border, width=2)
            self.canvas.create_text(
                left + 10, HEIGHT // 2, anchor="w", fill=text, font=self.font, text=self.fit(name, right - left - 20)
            )

    def hide(self) -> None:
        self.drawn = ()
        self.top.withdraw()


def listen(shared: dict) -> None:
    """komorebi writes its whole state to the pipe on every event, one JSON per line."""
    pipe = kernel32.CreateNamedPipeW(rf"\\.\pipe\{NAME_PIPE}", 1, 0, 1, 0, 1 << 16, 0, None)
    threading.Thread(target=komorebic, args=("subscribe-pipe", NAME_PIPE), daemon=True).start()
    kernel32.ConnectNamedPipe(pipe, None)
    shared["state"] = json.loads(komorebic("state"))
    buffer, size, pending = ctypes.create_string_buffer(1 << 16), wintypes.DWORD(), b""
    while kernel32.ReadFile(pipe, buffer, len(buffer), ctypes.byref(size), None):
        *lines, pending = (pending + buffer.raw[: size.value]).split(b"\n")
        if lines:
            shared["state"] = json.loads(lines[-1])["state"]
    shared["closed"] = True


def main() -> None:
    kernel32.CreateMutexW(None, False, "dotfiles-tabbar")
    if ctypes.get_last_error() == 183:
        return
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    root = tkinter.Tk()
    root.withdraw()
    font = tkinter.font.Font(family=FONT_FAMILY, size=-FONT_SIZE, weight="bold")
    bars: list[Bar] = []
    shared: dict = {"state": None, "closed": False}
    threading.Thread(target=listen, args=(shared,), daemon=True).start()

    # The titles change without an event of komorebi, so it looks again every moment.
    def render() -> None:
        if shared["closed"]:
            root.destroy()
            return
        found = stacks(shared["state"]) if shared["state"] else []
        while len(bars) < len(found):
            bars.append(Bar(root, font))
        for index, bar in enumerate(bars):
            bar.draw(*found[index]) if index < len(found) else bar.hide()
        root.after(100, render)

    render()
    root.mainloop()


if __name__ == "__main__":
    main()
