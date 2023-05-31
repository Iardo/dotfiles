import re
import subprocess
from pathlib import Path

SIZE_SECTOR = 512
GUID_ESP = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
FILES_CONFIG = ("EFI/BOOT/BOOT.conf", "EFI/BOOT/grub.cfg")
PATTERN_PARTITION = re.compile(r"GPT start and size\s*:\s*2\s+(\d+)\s+(\d+)")


def find_partition(report: str) -> tuple:
    """Start and size, in sectors, of the second GPT partition, the one a USB stick boots in UEFI mode."""
    match = PATTERN_PARTITION.search(report)
    if match is None:
        raise RuntimeError("the ISO has no second GPT partition, it cannot boot in UEFI mode")
    return int(match.group(1)), int(match.group(2))


def extract_partition(iso: Path, start: int, size: int, dest: Path) -> None:
    with open(iso, "rb") as source, open(dest, "wb") as target:
        source.seek(start * SIZE_SECTOR)
        target.write(source.read(size * SIZE_SECTOR))


def refresh_efi_partition(iso: Path, workdir: Path) -> None:
    """mkksiso edits the boot menus but only rebuilds the UEFI image as root, this copies the new menus into it."""
    report = subprocess.run(
        ["xorriso", "-indev", str(iso), "-report_system_area", "plain"], capture_output=True, text=True, check=True
    ).stdout
    start, size = find_partition(report)

    folder = workdir / "efi"
    folder.mkdir(parents=True, exist_ok=True)
    image = folder / "efiboot.img"
    extract_partition(iso, start, size, image)

    for name in FILES_CONFIG:
        extracted = folder / Path(name).name
        extracted.unlink(missing_ok=True)
        found = subprocess.run(
            ["osirrox", "-indev", str(iso), "-extract", f"/{name}", str(extracted)], capture_output=True, check=False
        )
        if found.returncode == 0 and extracted.exists():
            subprocess.run(["mcopy", "-o", "-i", str(image), str(extracted), f"::{Path(name).parent}/"], check=True)

    patched = iso.with_suffix(".patched")
    patched.unlink(missing_ok=True)
    subprocess.run(
        ["xorriso", "-indev", str(iso), "-outdev", str(patched), "-boot_image", "any", "replay",
         "-append_partition", "2", GUID_ESP, str(image)],
        check=True, env={"LANG": "C"},
    )
    patched.replace(iso)
    subprocess.run(["implantisomd5", str(iso)], check=True)
