#!/usr/bin/env python3
# Downloads a video or a playlist with yt-dlp, https://github.com/yt-dlp/yt-dlp
# A second argument is joined to the first with `=`, cmd splits a URL at that sign.

import subprocess
import sys
from pathlib import Path

PATH_DOWNLOAD = Path.home() / "Downloads" / "youtube"
PATH_FFMPEG = r"C:\Toolchain\ffmpeg\5.1\bin\ffmpeg.exe"

if len(sys.argv) < 2:
    sys.exit("usage: youtube-dl.py <url> [playlist]")

url = "=".join(sys.argv[1:3])
command = [
    "yt-dlp",
    "--ignore-errors",
    "--yes-playlist",
    "--no-check-certificate",
    "--format", "bestvideo[height<=1080][ext=mp4][vcodec^=avc]+bestaudio[ext=m4a]/best[ext=mp4]/best",
    "-P", str(PATH_DOWNLOAD),
    "-o", "%(uploader)s/%(playlist|Others)s/%(title)s.%(ext)s",
]
if Path(PATH_FFMPEG).is_file():
    command += ["--ffmpeg-location", PATH_FFMPEG]

print(f"Downloading: {url}\n", flush=True)
sys.exit(subprocess.call([*command, url]))
