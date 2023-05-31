#!/usr/bin/env python3

# Sets the picture of static/background as the wallpaper.
# `plan` shows what differs and fails when there is something, `apply` fixes it.

import ctypes
import subprocess
import sys
import winreg
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PICTURE = REPO / "static" / "background" / "rogerio-toledo-6XyQTCtJ3Qs-unsplash.jpg"
REGISTER = REPO / "static" / "registers" / "wallpaper-fill-enable.reg"
DESKTOP = r"Control Panel\Desktop"

SPI_SETDESKWALLPAPER, SAVE_AND_TELL = 20, 3


def differences() -> list:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, DESKTOP) as key:
        picture, style = (winreg.QueryValueEx(key, name)[0] for name in ("WallPaper", "WallpaperStyle"))
    found = [] if Path(picture) == PICTURE else [f"the wallpaper is not {PICTURE.name}"]
    return found if style == "10" else [*found, "the wallpaper does not fill the screen"]


def main():
    if sys.argv[1:] not in (["plan"], ["apply"]):
        sys.exit("usage: windows-wallpaper.py plan|apply")
    if sys.argv[1] == "apply":
        # The style is read when the picture is set, so it goes first.
        subprocess.run(["reg", "import", str(REGISTER)], check=True)
        if not ctypes.windll.user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, str(PICTURE), SAVE_AND_TELL):
            sys.exit("Windows did not take the wallpaper")
    found = differences()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
