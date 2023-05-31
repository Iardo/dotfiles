#!/usr/bin/env python3
# Downloads the Windows installers into ./cache

import shutil
import urllib.request
from pathlib import Path

DIR_CACHE = Path("cache")
APPS = (
    ("Discord", "discord-latest.exe", "https://discord.com/api/downloads/distributions/app/installers/latest?channel=stable&platform=win&arch=x64"),
    ("Free Download Manager", "fdm-latest.exe", "https://files2.freedownloadmanager.org/6/latest/fdm_x64_setup.exe"),
    ("Icaros", "icaros-3.3.4b1.exe", "https://github.com/Xanashi/Icaros/releases/download/v3.3.4b1/Icaros_v3.3.4_b1.exe"),
    ("Imgbrd Grabber", "imgbrd-grabber-7.13.0.exe", "https://github.com/Bionus/imgbrd-grabber/releases/download/v7.13.0/Grabber_v7.13.0_x64.exe"),
    ("Wezterm", "wezterm-20240203-110809-5046fc22.exe", "https://github.com/wezterm/wezterm/releases/download/20240203-110809-5046fc22/WezTerm-20240203-110809-5046fc22-setup.exe"),
    ("XNViewMP", "xnviewmp-latest.exe", "https://www.xnview.com/download.php?file=XnViewMP-win-x64.exe"),
)

DIR_CACHE.mkdir(exist_ok=True)
print("Downloading:")
for name, file, url in APPS:
    print(f"-  {name}", flush=True)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request) as response, (DIR_CACHE / file).open("wb") as out:
        shutil.copyfileobj(response, out)

input("\nPress Enter to finish the process...")
