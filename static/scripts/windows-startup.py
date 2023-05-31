#!/usr/bin/env python3
# Starts the bar, the window manager, the launcher and the window mover when they are not running.

import subprocess

APPS = (
    r"C:\Program Files\yasb\yasb.exe",
    r"C:\Program Files\glzr.io\GlazeWM\glazewm.exe",
    r"C:\Program Files\ueli\Ueli.exe",
    r"C:\Program Files\win-x-move\1.1\winxmove.exe",
)

running = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, check=True).stdout.lower()
for app in APPS:
    if f'"{app.rsplit(chr(92), 1)[-1].lower()}"' not in running:
        subprocess.Popen([app])
