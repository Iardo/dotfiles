import shutil
import subprocess
from pathlib import Path
from typing import Optional, Sequence

SIZE_DISK = "20G"
SIZE_DISK_INSTALL = "60G"
DISPLAY_WINDOW = "gtk,zoom-to-fit=on"
FIRMWARE_CODE = Path("/usr/share/edk2/ovmf/OVMF_CODE.fd")
FIRMWARE_VARS = Path("/usr/share/edk2/ovmf/OVMF_VARS.fd")


def create_overlay(base: Path, overlay: Path, size: str = SIZE_DISK) -> None:
    """A disposable disk on top of the base image, the base is never written."""
    subprocess.run(
        ["qemu-img", "create", "-q", "-f", "qcow2", "-b", str(base), "-F", "qcow2", str(overlay), size], check=True
    )


def build_command(overlay: Path, seed: Path, console: Path, memory: int, cpus: int, show: bool = False) -> list:
    return [
        "qemu-system-x86_64",
        "-enable-kvm",
        "-cpu", "host",
        "-m", str(memory),
        "-smp", str(cpus),
        "-display", DISPLAY_WINDOW if show else "none",
        "-serial", f"file:{console}",
        "-drive", f"file={overlay},if=virtio,format=qcow2",
        "-cdrom", str(seed),
        "-netdev", "user,id=net0",
        "-device", "virtio-net-pci,netdev=net0",
    ]


def create_blank_disk(disk: Path, size: str = SIZE_DISK_INSTALL) -> None:
    subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", str(disk), size], check=True)


def create_firmware_vars(dest: Path) -> None:
    """Each machine keeps its own UEFI variables, that is where the installer registers the boot entry."""
    shutil.copy(FIRMWARE_VARS, dest)


def uefi_arguments(vars_file: Path) -> list:
    return [
        "-drive", f"if=pflash,format=raw,readonly=on,file={FIRMWARE_CODE}",
        "-drive", f"if=pflash,format=raw,file={vars_file}",
    ]


def build_install_command(
    disk: Path, vars_file: Path, console: Path, memory: int, cpus: int, show: bool, installer: Optional[Path],
    stop_on_reboot: bool = False,
) -> list:
    """A machine with an empty disk and UEFI, with the installer ISO as a CD only while it installs."""
    command = [
        "qemu-system-x86_64",
        "-enable-kvm",
        "-cpu", "host",
        "-m", str(memory),
        "-smp", str(cpus),
        "-display", DISPLAY_WINDOW if show else "none",
        "-serial", f"file:{console}",
        *uefi_arguments(vars_file),
        "-drive", f"file={disk},if=virtio,format=qcow2",
        "-netdev", "user,id=net0",
        "-device", "virtio-net-pci,netdev=net0",
    ]
    if installer is not None:
        command += ["-drive", f"file={installer},media=cdrom,readonly=on", "-boot", "d"]
    if stop_on_reboot:
        command.append("-no-reboot")
    return command


def build_enter_command(overlay: Path, memory: int, cpus: int, vars_file: Optional[Path] = None) -> list:
    """Boots a kept disk with a window and no seed, to look around by hand."""
    return [
        "qemu-system-x86_64",
        "-enable-kvm",
        "-cpu", "host",
        "-m", str(memory),
        "-smp", str(cpus),
        "-display", DISPLAY_WINDOW,
        *(uefi_arguments(vars_file) if vars_file else []),
        "-drive", f"file={overlay},if=virtio,format=qcow2",
        "-netdev", "user,id=net0",
        "-device", "virtio-net-pci,netdev=net0",
    ]


def run(command: Sequence[str], timeout: Optional[int]) -> bool:
    """Runs the machine until it powers itself off, False when it had to be killed."""
    try:
        subprocess.run(list(command), timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return False
    return True
