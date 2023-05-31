#!/usr/bin/env python3
# Links the Windows configuration to the repo, it asks for administrator rights because symlinks need them.

import ctypes
import subprocess
import sys
from pathlib import Path

DOTFILES = Path(r"C:\Dotfiles")
HOME = Path.home()
FOLDERS = (HOME / ".config", HOME / ".glzr")
LINKS = (
    (r"config\app\glazewm\config.win.yaml", r".glzr\glazewm\config.yaml"),
    (r"config\app\komorebi\komorebi.bar.win.json", r"komorebi.bar.json"),
    (r"config\app\komorebi\komorebi.win.json", r"komorebi.json"),
    (r"config\app\mpv", r"AppData\Roaming\mpv"),
    (r"config\app\ueli\ueli9.settings.json", r"AppData\Roaming\ueli\ueli9.settings.json"),
    (r"config\app\wezterm", r".config\wezterm"),
    (r"config\app\yasb\config.win.yaml", r".config\yasb\config.yaml"),
    (r"config\app\yasb\styles.win.css", r".config\yasb\styles.css"),
)


def main() -> None:
    if not ctypes.windll.shell32.IsUserAnAdmin():
        arguments = subprocess.list2cmdline([str(Path(__file__).resolve()), *sys.argv[1:]])
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, arguments, None, 1)
        return

    for folder in FOLDERS:
        folder.mkdir(exist_ok=True)
    for name_source, name_dest in LINKS:
        source, dest = DOTFILES / name_source, HOME / name_dest
        if not source.exists():
            print(f'Path: "{source}" does not exist.')
            break
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.symlink_to(source, target_is_directory=source.is_dir())
    input("\nPress Enter to finish the process...")


main()
