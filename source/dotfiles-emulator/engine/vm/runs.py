from pathlib import Path
from typing import Optional

DISK = "disk.qcow2"
VARS = "vars.fd"


def kept_disk(runs: Path, name: Optional[str] = None) -> Optional[Path]:
    """The disk of the named run, or of the newest run that kept one."""
    if name:
        disk = runs / name / DISK
        return disk if disk.exists() else None
    disks = sorted(runs.glob(f"*/{DISK}")) if runs.exists() else []
    return disks[-1] if disks else None
