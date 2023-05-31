import shutil
import socket
import subprocess
import time
from pathlib import Path
from typing import Optional, Sequence

from engine.vm.qemu import DISPLAY_WINDOW

SIZE_DISK_WINDOWS = "80G"
VARS_WINDOWS = "vars.qcow2"
FIRMWARE_CODE_SECURE = Path("/usr/share/edk2/ovmf/OVMF_CODE_4M.secboot.qcow2")
FIRMWARE_VARS_SECURE = Path("/usr/share/edk2/ovmf/OVMF_VARS_4M.secboot.qcow2")
# The CD asks for a key during a few seconds, later keys would land in the setup.
SECONDS_KEYS = 20
# The evaluation lasts 90 days from the install, the base is made again before that.
DAYS_BASE = 80


def base_expired(disk: Path, now: float) -> bool:
    """
    True when there is no base disk or it is too old, nothing writes it after the install.
    """
    return not disk.exists() or now - disk.stat().st_mtime >= DAYS_BASE * 24 * 60 * 60


def create_firmware_vars_secure(dest: Path) -> None:
    shutil.copy(FIRMWARE_VARS_SECURE, dest)


def build_tpm_command(state: Path, control: Path) -> list:
    return [
        "swtpm", "socket", "--tpm2", "--terminate",
        "--tpmstate", f"dir={state}",
        "--ctrl", f"type=unixio,path={control}",
    ]


def build_windows_command(
    disk: Path, vars_file: Path, console: Path, control_tpm: Path, monitor: Path, memory: int, cpus: int, show: bool, cds: Sequence[Path],
) -> list:
    """
    Only devices Windows has drivers for, with the Secure Boot and TPM it asks for.
    """
    command = [
        "qemu-system-x86_64",
        "-enable-kvm",
        "-machine", "q35,smm=on",
        "-global", "driver=cfi.pflash01,property=secure,value=on",
        "-cpu", "host",
        "-m", str(memory),
        "-smp", str(cpus),
        "-display", DISPLAY_WINDOW if show else "none",
        "-serial", f"file:{console}",
        "-monitor", f"unix:{monitor},server,nowait",
        "-drive", f"if=pflash,format=qcow2,readonly=on,file={FIRMWARE_CODE_SECURE}",
        "-drive", f"if=pflash,format=qcow2,file={vars_file}",
        "-chardev", f"socket,id=tpm,path={control_tpm}",
        "-tpmdev", "emulator,id=tpm0,chardev=tpm",
        "-device", "tpm-crb,tpmdev=tpm0",
        "-drive", f"file={disk},if=none,id=disk,format=qcow2",
        "-device", "ide-hd,drive=disk,bus=ide.0",
        "-netdev", "user,id=net0",
        "-device", "e1000e,netdev=net0",
    ]
    for index, cd in enumerate(cds):
        command += [
            "-drive", f"file={cd},if=none,id=cd{index},media=cdrom,readonly=on",
            "-device", f"ide-cd,drive=cd{index},bus=ide.{index + 1}",
        ]
    return command


def wait_for(path: Path, seconds: int = 10) -> None:
    end = time.monotonic() + seconds
    while not path.exists():
        if time.monotonic() > end:
            raise RuntimeError(f"{path} never appeared")
        time.sleep(0.1)


def press_keys(monitor: Path, process: subprocess.Popen, seconds: float = SECONDS_KEYS) -> None:
    wait_for(monitor)
    end = time.monotonic() + seconds
    with socket.socket(socket.AF_UNIX) as connection:
        connection.connect(str(monitor))
        while time.monotonic() < end and process.poll() is None:
            connection.sendall(b"sendkey ret\n")
            time.sleep(1)


def run_windows(
    command: Sequence[str], command_tpm: Sequence[str], control_tpm: Path, monitor: Path, timeout: Optional[int], boot_cd: bool,
) -> bool:
    """
    Boots the machine, from the CD with `boot_cd`, and waits until the machine powers itself off, False when it had to be killed.
    """
    tpm = subprocess.Popen(list(command_tpm))
    machine = None
    try:
        wait_for(control_tpm)
        start = time.monotonic()
        machine = subprocess.Popen(list(command))
        if boot_cd:
            press_keys(monitor, machine)
        machine.wait(None if timeout is None else max(timeout - (time.monotonic() - start), 0))
    except subprocess.TimeoutExpired:
        return False
    finally:
        for process in (machine, tpm):
            if process is not None and process.poll() is None:
                process.kill()
                process.wait()
    return True
