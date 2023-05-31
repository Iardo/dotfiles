"""
A copy of dmenu for Windows, a line over the top bar with the apps of the Start menu.
The first run stays in memory, every next one only asks it to show.
With `--hidden` it only loads, for the login, without showing itself.
"""

import ctypes
import json
import os
import subprocess
import sys
import threading
from ctypes import wintypes
from pathlib import Path

# The colors and font of dmenu-run.sh, and the height and font size of the bar.
COLOR_BACKGROUND = "#000000"
COLOR_SELECTED = "#b8ff3d"
COLOR_TEXT = "#FFFFFF"
FONT_FAMILY = "Iosevka Custom"
# In pixels of the screen, like on Linux, whatever the scale of Windows is.
FONT_SIZE = 32
HEIGHT_BAR = 48
NAME_EVENT = "dotfiles-dmenu"
VK_LBUTTON = 0x01
TITLE = "dmenu"
ID_EXPLORER = "Microsoft.Windows.Explorer"
PATH_CACHE = Path(os.environ["LOCALAPPDATA"]) / "dotfiles/dmenu.json"

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32")
kernel32.CreateEventW.restype = wintypes.HANDLE
kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel32.SetEvent.argtypes = [wintypes.HANDLE]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetAncestor.restype = wintypes.HWND


def list_apps() -> dict[str, str]:
    """Name and id of every app of the Start menu, the Store ones included."""
    command = "[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-StartApps | ConvertTo-Json -Compress"
    done = subprocess.run(
        ["powershell", "-NoProfile", "-Command", command],
        capture_output=True, encoding="utf-8", check=True, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return {app["Name"]: app["AppID"] for app in json.loads(done.stdout)}


def edit(text: str, everything: bool, key: str, control: bool, char: str) -> tuple[str, bool] | None:
    """The new text and if it is all selected, None when the key does not edit."""
    if control and key.lower() == "a":
        return text, bool(text)
    if control and key.lower() == "u":
        return "", False
    if control and key.lower() == "w" or key == "BackSpace":
        if everything:
            return "", False
        if not control:
            return text[:-1], False
        kept = text.rstrip()
        return kept[: kept.rfind(" ") + 1], False
    if char and char.isprintable() and not control:
        return ("" if everything else text) + char, False
    return None


def match(names: list[str], text: str) -> list[str]:
    """Like dmenu, every word must appear, the exact name goes first and then the ones that start with it."""
    words = text.lower().split()
    found = [name for name in names if all(word in name.lower() for word in words)]
    typed = text.lower()
    return sorted(found, key=lambda name: (name.lower() != typed, not name.lower().startswith(typed), name.lower()))


class Menu:
    def __init__(self, tkinter, font_module) -> None:
        self.apps: dict[str, str] = {}
        # The list the line was filtered from, a refresh replaces `apps`.
        self.listed: dict[str, str] = {}
        self.found: list[str] = []
        self.first = 0
        self.selected = 0
        self.text = ""
        self.everything = False
        self.visible = False
        if PATH_CACHE.exists():
            self.apps = json.loads(PATH_CACHE.read_text(encoding="utf-8"))
        else:
            self.refresh()

        self.root = tkinter.Tk()
        self.root.title(TITLE)
        self.root.withdraw()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.font = font_module.Font(family=FONT_FAMILY, size=-FONT_SIZE)
        self.space = self.font.measure("  ")
        self.canvas = tkinter.Canvas(self.root, bg=COLOR_BACKGROUND, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_click)
        self.root.bind("<Key>", self.on_key)
        self.root.bind("<FocusOut>", lambda _: self.root.after(10, self.on_focus_out))

    def refresh(self) -> None:
        self.apps = list_apps()
        PATH_CACHE.parent.mkdir(parents=True, exist_ok=True)
        PATH_CACHE.write_text(json.dumps(self.apps), encoding="utf-8")

    def show(self) -> None:
        self.text = ""
        self.everything = False
        self.filter()
        self.root.geometry(f"{self.root.winfo_screenwidth()}x{HEIGHT_BAR}+0+0")
        self.root.deiconify()
        self.root.update()
        self.take_focus()
        self.visible = True
        self.draw()
        # Apps installed since the last time show up while the line is open.
        threading.Thread(target=self.refresh, daemon=True).start()

    def take_focus(self) -> None:
        # Windows only gives the focus to a background program that joins the input of the focused one.
        window = user32.GetAncestor(self.root.winfo_id(), 2)
        other = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
        own = kernel32.GetCurrentThreadId()
        user32.AttachThreadInput(own, other, True)
        user32.SetForegroundWindow(window)
        user32.AttachThreadInput(own, other, False)
        self.root.focus_force()

    def on_focus_out(self) -> None:
        # Only a click outside closes it, the focus that follows the mouse is taken back, i3 keeps the keyboard.
        if user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000:
            self.hide()
        elif self.visible and not self.root.focus_displayof():
            self.take_focus()

    def hide(self) -> None:
        if not self.visible:
            return
        self.visible = False
        self.root.withdraw()

    def filter(self) -> None:
        self.listed = self.apps
        self.found = match(list(self.listed), self.text)
        self.first = self.selected = 0

    def width(self, name: str) -> int:
        return self.font.measure(name) + self.space

    def last(self, first: int) -> int:
        """The index after the last name that fits in the line from `first`."""
        x = self.start()
        end = self.root.winfo_screenwidth() - self.width(">")
        index = first
        while index < len(self.found) and (x := x + self.width(self.found[index])) <= end:
            index += 1
        return max(index, first + 1)

    def start(self) -> int:
        return self.root.winfo_screenwidth() // 6 + self.width("<")

    def label(self, x: int, text: str, color: str = COLOR_TEXT, tag: str = "") -> None:
        self.canvas.create_text(x, HEIGHT_BAR // 2, text=text, anchor="w", fill=color, font=self.font, tags=tag)

    def draw(self) -> None:
        self.canvas.delete("all")
        if self.everything:
            end = self.space // 2 + self.font.measure(self.text)
            self.canvas.create_rectangle(self.space // 2, 4, end, HEIGHT_BAR - 4, fill=COLOR_SELECTED, width=0)
        self.label(self.space // 2, self.text, COLOR_BACKGROUND if self.everything else COLOR_TEXT)
        cursor = self.space // 2 + self.font.measure(self.text)
        self.canvas.create_line(cursor + 1, 6, cursor + 1, HEIGHT_BAR - 6, fill=COLOR_TEXT, width=2)
        # The pages of dmenu, the line moves as a whole when the selection leaves it.
        if self.selected < self.first:
            self.first = 0
        while self.selected >= self.last(self.first):
            self.first = self.last(self.first)
        x = self.start()
        if self.first > 0:
            self.label(x - self.width("<"), "<")
        end = min(self.last(self.first), len(self.found))
        for index in range(self.first, end):
            name = self.found[index]
            color = COLOR_SELECTED if index == self.selected else COLOR_TEXT
            self.label(x + self.space // 2, name, color, f"item{index}")
            x += self.width(name)
        if end < len(self.found):
            self.label(self.root.winfo_screenwidth() - self.width(">"), ">")

    def run(self, shift: bool) -> None:
        # Shift runs what is typed, like dmenu.
        if self.found and not shift:
            target = f"shell:AppsFolder\\{self.listed[self.found[self.selected]]}"
        else:
            target = self.text.strip()
        # By its app id Explorer may only bring up a window already open somewhere else.
        if target.endswith(ID_EXPLORER):
            target = "explorer.exe"
        self.hide()
        if target:
            try:
                os.startfile(target)
            except OSError:
                pass

    def on_click(self, event) -> None:
        for tag in self.canvas.gettags("current"):
            if tag.startswith("item"):
                self.selected = int(tag.removeprefix("item"))
                self.run(False)

    def on_key(self, event) -> None:
        key, control = event.keysym, event.state & 0x4
        if key == "Escape":
            self.hide()
            return
        if key in ("Return", "KP_Enter"):
            self.run(bool(event.state & 0x1))
            return
        if key in ("Left", "Up"):
            self.everything = False
            self.selected = max(self.selected - 1, 0)
        elif key in ("Right", "Down"):
            self.everything = False
            self.selected = min(self.selected + 1, max(len(self.found) - 1, 0))
        elif key == "Tab" and self.found:
            self.text, self.everything = self.found[self.selected], False
            self.filter()
        elif edited := edit(self.text, self.everything, key, bool(control), event.char):
            changed = edited[0] != self.text
            self.text, self.everything = edited
            if changed:
                self.filter()
        self.draw()

    def wait(self, signal: int) -> None:
        if kernel32.WaitForSingleObject(signal, 0) == 0:
            self.hide() if self.visible else self.show()
        # Tk is only touched from this thread, the refresh only replaces the list.
        if self.visible and self.apps != self.listed:
            self.filter()
            self.draw()
        self.root.after(30, self.wait, signal)


def main() -> None:
    hidden = "--hidden" in sys.argv[1:]
    # An event that resets itself once the menu sees it.
    signal = kernel32.CreateEventW(None, False, False, NAME_EVENT)
    if ctypes.get_last_error() == 183:
        if not hidden:
            user32.AllowSetForegroundWindow(-1)
            kernel32.SetEvent(signal)
        return
    # Imported here, the runs that only signal do not pay for it.
    import tkinter
    import tkinter.font

    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    menu = Menu(tkinter, tkinter.font)
    if not hidden:
        kernel32.SetEvent(signal)
    menu.wait(signal)
    menu.root.mainloop()


if __name__ == "__main__":
    main()
