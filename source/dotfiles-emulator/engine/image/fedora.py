import hashlib
import re
import urllib.request
from pathlib import Path
from typing import Callable, Optional

URL_IMAGES = "https://download.fedoraproject.org/pub/fedora/linux/releases/{release}/Cloud/x86_64/images"
PATTERN_IMAGE = re.compile(r"Fedora-Cloud-Base-Generic-(\d+)-([\d.]+)\.x86_64\.qcow2")


def latest_image(listing: str) -> Optional[str]:
    """The newest Generic cloud image named in a directory listing."""
    found = {match.group(0): tuple(int(part) for part in match.group(2).split(".")) for match in PATTERN_IMAGE.finditer(listing)}
    return max(found, key=found.get) if found else None


def name_local(name: str) -> str:
    """The name in the cache, in lower kebab case, the mirror and its checksum keep their own."""
    return name.lower().replace("_", "-")


def checksum_name(image: str) -> str:
    release, build = PATTERN_IMAGE.fullmatch(image).group(1, 2)
    return f"Fedora-Cloud-{release}-{build}-x86_64-CHECKSUM"


def expected_checksum(text: str, image: str) -> Optional[str]:
    match = re.search(rf"SHA256 \({re.escape(image)}\) = ([0-9a-f]{{64}})", text)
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
    with urllib.request.urlopen(url) as response, open(dest, "wb") as handle:
        while block := response.read(1 << 20):
            handle.write(block)


def ensure_image(
    cache: Path,
    release: str,
    fetch: Callable[[str], str] = fetch_text,
    fetch_file: Callable[[str, Path], None] = download,
) -> Path:
    """Returns the base image, downloading it first when it is not in the cache, and checks its hash."""
    base = URL_IMAGES.format(release=release)
    image = latest_image(fetch(base + "/"))
    if image is None:
        raise RuntimeError(f"no Fedora {release} cloud image found at {base}")

    cache.mkdir(parents=True, exist_ok=True)
    path = cache / name_local(image)
    expected = expected_checksum(fetch(f"{base}/{checksum_name(image)}"), image)
    if expected is None:
        raise RuntimeError(f"no checksum for {image}")
    if not path.exists():
        fetch_file(f"{base}/{image}", path)
    if sha256_of(path) != expected:
        raise RuntimeError(f"{path} does not match its checksum, delete it and try again")
    return path
