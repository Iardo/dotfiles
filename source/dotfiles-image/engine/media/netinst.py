import hashlib
import re
import urllib.request
from pathlib import Path
from typing import Callable, Optional

URL_ISOS = "https://download.fedoraproject.org/pub/fedora/linux/releases/{release}/Everything/x86_64/iso"
PATTERN_NETINST = re.compile(r"Fedora-Everything-netinst-x86_64-(\d+)-([\d.]+)\.iso")


def latest_netinst(listing: str) -> Optional[str]:
    """The newest netinst ISO named in a directory listing."""
    found = {match.group(0): tuple(int(part) for part in match.group(2).split(".")) for match in PATTERN_NETINST.finditer(listing)}
    return max(found, key=found.get) if found else None


def name_local(name: str) -> str:
    """The name in the cache, in lower kebab case, the mirror and its checksum keep their own."""
    return name.lower().replace("_", "-")


def checksum_name(iso: str) -> str:
    release, build = PATTERN_NETINST.fullmatch(iso).group(1, 2)
    return f"Fedora-Everything-{release}-{build}-x86_64-CHECKSUM"


def expected_checksum(text: str, iso: str) -> Optional[str]:
    match = re.search(rf"SHA256 \({re.escape(iso)}\) = ([0-9a-f]{{64}})", text)
    return match.group(1) if match else None


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch_text(url: str) -> str:
    with urllib.request.urlopen(url) as response:
        return response.read().decode("utf-8", errors="replace")


def download(url: str, dest: Path) -> None:
    partial = dest.with_suffix(".part")
    with urllib.request.urlopen(url) as response, open(partial, "wb") as handle:
        while block := response.read(1 << 20):
            handle.write(block)
    partial.rename(dest)


def ensure_netinst(
    cache: Path,
    release: str,
    fetch: Callable[[str], str] = fetch_text,
    fetch_file: Callable[[str, Path], None] = download,
) -> Path:
    """Returns the netinst ISO, downloading it first when it is not in the cache, and checks its hash."""
    base = URL_ISOS.format(release=release)
    iso = latest_netinst(fetch(base + "/"))
    if iso is None:
        raise RuntimeError(f"no Fedora {release} netinst ISO found at {base}")

    cache.mkdir(parents=True, exist_ok=True)
    path = cache / name_local(iso)
    expected = expected_checksum(fetch(f"{base}/{checksum_name(iso)}"), iso)
    if expected is None:
        raise RuntimeError(f"no checksum for {iso}")
    if not path.exists():
        fetch_file(f"{base}/{iso}", path)
    if sha256_of(path) != expected:
        raise RuntimeError(f"{path} does not match its checksum, delete it and try again")
    return path
