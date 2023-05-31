import urllib.request
from pathlib import Path
from typing import Callable

# Windows 11 Enterprise Evaluation 26H2, x64, en-us, the link the Evaluation Center publishes.
URL_ISO = "https://go.microsoft.com/fwlink/?LinkId=2382600&clcid=0x409&culture=en-us&country=us"
NAME_ISO = "windows-11-enterprise-eval.iso"


def download(url: str, dest: Path) -> None:
    """
    Microsoft publishes no hash for this image, the size the server announces is what can be checked.
    """
    with urllib.request.urlopen(url) as response, open(dest, "wb") as handle:
        expected = int(response.headers["Content-Length"])
        while block := response.read(1 << 20):
            handle.write(block)
    if dest.stat().st_size != expected:
        raise RuntimeError(f"the download of {url} was cut, run it again")


def ensure_iso(cache: Path, fetch_file: Callable[[str, Path], None] = download) -> Path:
    """
    Returns the installer ISO, downloading it first when it is not in the cache.
    """
    path = cache / NAME_ISO
    if path.exists():
        return path
    cache.mkdir(parents=True, exist_ok=True)
    part = path.with_name(NAME_ISO + ".part")
    print(f"downloading {NAME_ISO}, about 8 GB")
    fetch_file(URL_ISO, part)
    part.rename(path)
    return path
