#!/usr/bin/env python3

import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional, Sequence

from engine.cloud.seed import USER, build_seed
from engine.config.host import host_platform
from engine.globals.paths import Paths
from engine.image.fedora import ensure_image
from engine.image.windows import ensure_iso
from engine.result.verdict import read_verdict
from engine.vm.qemu import (
    build_command,
    build_enter_command,
    build_install_command,
    create_blank_disk,
    create_firmware_vars,
    create_overlay,
    run,
)
from engine.vm.runs import DISK, VARS, kept_disk
from engine.vm.windows import (
    SIZE_DISK_WINDOWS,
    VARS_WINDOWS,
    base_expired,
    build_tpm_command,
    build_windows_command,
    create_firmware_vars_secure,
    run_windows,
)
from engine.windows.answers import READY, build_answers
from engine.windows.answers import USER as USER_WINDOWS
from engine.windows.guest import HOST_TEST, build_run_cd
from core.paths import module

RELEASE = "44"
EXIT_FAILED = 1
EXIT_ERROR = 2
EXIT_TIMEOUT = 3
HOST_ISO = "iardo-desktop-game-gnu"
USER_ISO = "admin"
MINUTES_INSTALL = 45
MEMORY_LINUX = 4096
MEMORY_WINDOWS = 6144
CPUS_WINDOWS = 4
MINUTES_BASE = 90


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Apply a host in a throwaway virtual machine and check it.")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("image", help="download the Fedora cloud image and check it")
    commands.add_parser("clean", help="delete the files of every previous run")

    enter = commands.add_parser("enter", help="boot the disk a run kept, with a window, to look around by hand")
    enter.add_argument("--run", help="name of the run, default: the newest one that kept its disk")
    enter.add_argument("--memory", type=int, help=f"memory in MB, default: {MEMORY_LINUX}, {MEMORY_WINDOWS} for a Windows disk")
    enter.add_argument("--cpus", type=int, default=4)

    test = commands.add_parser("test", help="boot a machine, apply the host in it and check the result")
    test.add_argument("--host", default="@test-fedora", help=f"folder under host/ or docs/samples/ to apply, default: @test-fedora, {HOST_TEST} for Windows")
    test.add_argument("--memory", type=int, help=f"memory in MB, default: {MEMORY_LINUX}, {MEMORY_WINDOWS} for a Windows host")
    test.add_argument("--cpus", type=int, default=4)
    test.add_argument("--timeout", type=int, default=60, help="minutes before the machine is killed")
    test.add_argument("--show", action="store_true", help="open a window to watch the machine while it runs")
    test.add_argument("--keep", action="store_true", help="keep the disk of the run, `enter` boots it later")

    iso = commands.add_parser("iso", help="install from the installer ISO on an empty disk, then check the first boot")
    iso.add_argument("--host", default=HOST_ISO, help=f"folder under host/ the ISO applies, default: {HOST_ISO}")
    iso.add_argument("--memory", type=int, default=4096, help="memory in MB")
    iso.add_argument("--cpus", type=int, default=4)
    iso.add_argument("--timeout", type=int, default=60, help="minutes the first boot may take before the machine is killed")
    iso.add_argument("--show", action="store_true", help="open a window to watch the machine while it runs")
    iso.add_argument("--keep", action="store_true", help="keep the disk of the run, `enter` boots it later")
    iso.add_argument("--interactive", action="store_true", help="build the ISO that asks its questions and answer them yourself in a window")

    base = commands.add_parser("base", help="install Windows without questions and keep its disk as the base of the Windows runs")
    base.add_argument("--memory", type=int, default=MEMORY_WINDOWS, help="memory in MB")
    base.add_argument("--cpus", type=int, default=CPUS_WINDOWS)
    base.add_argument("--timeout", type=int, default=MINUTES_BASE, help="minutes before the machine is killed")
    base.add_argument("--show", action="store_true", help="open a window to watch the machine while it runs")

    golden = commands.add_parser("golden", help="install from the ISO and save the result as a disk for virtual machines")
    golden.add_argument("--host", default=HOST_ISO, help=f"folder under host/ the ISO applies, default: {HOST_ISO}")
    golden.add_argument("--memory", type=int, default=4096, help="memory in MB")
    golden.add_argument("--cpus", type=int, default=4)
    golden.add_argument("--timeout", type=int, default=60, help="minutes the first boot may take before the machine is killed")
    return parser.parse_args(argv)


def command_test(args: argparse.Namespace, paths: Paths) -> int:
    platform = host_platform(paths.repo, args.host)
    if not platform:
        print(f"no manifest with a platform for the host {args.host}")
        return EXIT_ERROR
    if platform == "win":
        return command_test_windows(args, paths)
    memory = args.memory or MEMORY_LINUX
    base = ensure_image(paths.cache_linux, RELEASE)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    folder = paths.runs / stamp
    folder.mkdir(parents=True)
    overlay, console = folder / DISK, folder / "console.log"

    create_overlay(base, overlay)
    seed = build_seed(folder, paths.repo, args.host, f"{args.host}-{stamp}")
    print(f"run {folder}, console in {console}")

    finished = run(build_command(overlay, seed, console, memory, args.cpus, args.show), args.timeout * 60)
    verdict = read_verdict(console.read_text(errors="replace")) if console.exists() else None
    seed.unlink(missing_ok=True)
    if args.keep:
        print(f"disk kept in {overlay}, boot it with `main.py enter`, log in as {USER} with password {USER}")
    else:
        overlay.unlink(missing_ok=True)

    if verdict is None:
        print("the machine never reported a result" + ("" if finished else f", it was killed after {args.timeout} minutes"))
        return EXIT_ERROR if finished else EXIT_TIMEOUT
    print(verdict.summary())
    return 0 if verdict.passed else EXIT_FAILED


def command_test_windows(args: argparse.Namespace, paths: Paths) -> int:
    base = paths.cache_windows / "base"
    if base_expired(base / DISK, time.time()):
        print("there is no Windows base disk or its evaluation is about to end, making it first")
        code = command_base(argparse.Namespace(memory=MEMORY_WINDOWS, cpus=CPUS_WINDOWS, timeout=MINUTES_BASE, show=False), paths)
        if code != 0:
            return code
    folder = paths.runs_windows / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    disk, vars_file, console, tpm = folder / DISK, folder / VARS_WINDOWS, folder / "console.log", folder / "tpm"
    create_overlay(base / DISK, disk, SIZE_DISK_WINDOWS)
    shutil.copy(base / VARS_WINDOWS, vars_file)
    shutil.copytree(base / "tpm", tpm)
    cd = build_run_cd(folder, paths.repo, args.host)
    memory = args.memory or MEMORY_WINDOWS

    with tempfile.TemporaryDirectory(prefix="dotfiles-") as sockets:
        control, monitor = Path(sockets) / "tpm.sock", Path(sockets) / "monitor.sock"
        command = build_windows_command(disk, vars_file, console, control, monitor, memory, args.cpus, args.show, [cd])
        print(f"run {folder}, console in {console}, monitor in {monitor}")
        finished = run_windows(command, build_tpm_command(tpm, control), control, monitor, args.timeout * 60, boot_cd=False)

    verdict = read_verdict(console.read_text(errors="replace")) if console.exists() else None
    cd.unlink(missing_ok=True)
    shutil.rmtree(folder / "run", ignore_errors=True)
    if args.keep:
        print(f"disk kept in {disk}, its user is {USER_WINDOWS} with password {USER_WINDOWS}")
    else:
        disk.unlink(missing_ok=True)
        vars_file.unlink(missing_ok=True)
        shutil.rmtree(tpm, ignore_errors=True)

    if verdict is None:
        print("the machine never reported a result" + ("" if finished else f", it was killed after {args.timeout} minutes"))
        return EXIT_ERROR if finished else EXIT_TIMEOUT
    print(verdict.summary())
    return 0 if verdict.passed else EXIT_FAILED


def build_installer(paths: Paths, host: str, dest: Path, unattended: bool) -> None:
    command = [sys.executable, str(module(paths.repo, "image") / "main.py"), "build", "--host", host, "--finish", "poweroff", "--out", str(dest)]
    subprocess.run(command + (["--unattended"] if unattended else []), check=True)


def iso_flow(args: argparse.Namespace, paths: Paths) -> tuple:
    """Installs from the ISO and boots the result, returns the exit code and the folder of the run."""
    folder = paths.runs / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    installer, disk, vars_file = folder / "installer.iso", folder / DISK, folder / VARS
    log_install, console = folder / "install.log", folder / "console.log"
    show = args.show or args.interactive

    build_installer(paths, args.host, installer, unattended=not args.interactive)
    create_blank_disk(disk)
    create_firmware_vars(vars_file)
    print(f"run {folder}, install log in {log_install}, first boot log in {console}")

    print("installing from the ISO" + (", answer the installer in the window, the machine stops when it would reboot" if args.interactive else ""))
    command = build_install_command(disk, vars_file, log_install, args.memory, args.cpus, show, installer, stop_on_reboot=args.interactive)
    installed = run(command, None if args.interactive else MINUTES_INSTALL * 60)
    installer.unlink(missing_ok=True)
    if not installed:
        print(f"the installation did not finish in {MINUTES_INSTALL} minutes, look at {log_install}")
        return EXIT_TIMEOUT, folder

    print("first boot")
    command = build_install_command(disk, vars_file, console, args.memory, args.cpus, show, None)
    finished = run(command, None if args.interactive else args.timeout * 60)
    if args.interactive:
        print(f"disk kept in {disk}, the first boot log is /var/log/dotfiles-firstboot.log in it, boot it again with `main.py enter`")
        return 0, folder

    verdict = read_verdict(console.read_text(errors="replace")) if console.exists() else None
    if verdict is None:
        print("the machine never reported a result" + ("" if finished else f", it was killed after {args.timeout} minutes"))
        return (EXIT_ERROR if finished else EXIT_TIMEOUT), folder
    print(verdict.summary())
    return (0 if verdict.passed else EXIT_FAILED), folder


def command_iso(args: argparse.Namespace, paths: Paths) -> int:
    code, folder = iso_flow(args, paths)
    if args.keep or args.interactive:
        print(f"the disk is in {folder / DISK}, log in as {USER_ISO} with password {USER_ISO} when the run was unattended")
    else:
        (folder / DISK).unlink(missing_ok=True)
        (folder / VARS).unlink(missing_ok=True)
    return code


def command_golden(args: argparse.Namespace, paths: Paths) -> int:
    """The unattended install, cleaned of what belongs to one machine and compressed into a disk to reuse."""
    options = argparse.Namespace(host=args.host, memory=args.memory, cpus=args.cpus, timeout=args.timeout, show=False, interactive=False)
    code, folder = iso_flow(options, paths)
    if code != 0:
        print(f"no golden image, the run failed, its files are in {folder}")
        return code

    disk = folder / DISK
    subprocess.run(["virt-sysprep", "-q", "-a", str(disk)], check=True)
    golden = paths.cache_linux / f"{args.host}-golden.qcow2"
    golden.parent.mkdir(parents=True, exist_ok=True)
    golden.unlink(missing_ok=True)
    subprocess.run(["qemu-img", "convert", "-c", "-O", "qcow2", str(disk), str(golden)], check=True)
    shutil.rmtree(folder, ignore_errors=True)
    print(f"{golden}\nuser {USER_ISO} with password {USER_ISO}, a virtual machine disk, it does not install a real machine")
    return 0


def command_base(args: argparse.Namespace, paths: Paths) -> int:
    cache = paths.cache_windows
    installer = ensure_iso(cache)
    base, work = cache / "base", cache / "base.part"
    shutil.rmtree(work, ignore_errors=True)
    tpm = work / "tpm"
    tpm.mkdir(parents=True)
    disk, vars_file, console = work / DISK, work / VARS_WINDOWS, work / "console.log"
    create_blank_disk(disk, SIZE_DISK_WINDOWS)
    create_firmware_vars_secure(vars_file)
    answers = build_answers(work)

    # The path of a socket has a short limit, the folder of the repo can be longer than that.
    with tempfile.TemporaryDirectory(prefix="dotfiles-") as sockets:
        control, monitor = Path(sockets) / "tpm.sock", Path(sockets) / "monitor.sock"
        command = build_windows_command(disk, vars_file, console, control, monitor, args.memory, args.cpus, args.show, [installer, answers])
        print(f"installing Windows in {work}, monitor in {monitor}")
        finished = run_windows(command, build_tpm_command(tpm, control), control, monitor, args.timeout * 60, boot_cd=True)

    if not console.exists() or READY not in console.read_text(errors="replace"):
        print("Windows never reached its first session" + ("" if finished else f", it was killed after {args.timeout} minutes"))
        return EXIT_ERROR if finished else EXIT_TIMEOUT
    shutil.rmtree(base, ignore_errors=True)
    work.rename(base)
    # A disk kept by a run was made on top of the old base and does not work on this one.
    for stale in paths.runs_windows.glob(f"*/{DISK}"):
        stale.unlink()
        print(f"deleted {stale}, it belonged to the previous base")
    print(f"base disk in {base / DISK}")
    return 0


def command_enter(args: argparse.Namespace, paths: Paths) -> int:
    disks = [kept_disk(runs, args.run) for runs in (paths.runs, paths.runs_windows)]
    disk = max(filter(None, disks), key=lambda item: item.parent.name, default=None)
    if disk is None:
        print("no run kept its disk, run `test --keep` first")
        return EXIT_ERROR
    if disk.parent.parent == paths.runs_windows:
        return enter_windows(args, disk)
    print(f"booting {disk}, log in as {USER} (runs of `iso`: {USER_ISO}) with the same password, close the window to stop it")
    vars_file = disk.with_name(VARS)
    memory = args.memory or MEMORY_LINUX
    run(build_enter_command(disk, memory, args.cpus, vars_file if vars_file.exists() else None), timeout=None)
    return 0


def enter_windows(args: argparse.Namespace, disk: Path) -> int:
    folder = disk.parent
    tpm, vars_file, console = folder / "tpm", folder / VARS_WINDOWS, folder / "enter.log"
    print(f"booting {disk}, it logs in as {USER_WINDOWS} by itself, close the window to stop it")
    with tempfile.TemporaryDirectory(prefix="dotfiles-") as sockets:
        control, monitor = Path(sockets) / "tpm.sock", Path(sockets) / "monitor.sock"
        command = build_windows_command(disk, vars_file, console, control, monitor, args.memory or MEMORY_WINDOWS, args.cpus, True, [])
        print(f"monitor in {monitor}")
        run_windows(command, build_tpm_command(tpm, control), control, monitor, None, boot_cd=False)
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    paths = Paths.discover()
    if args.command == "image":
        print(ensure_image(paths.cache_linux, RELEASE))
        return 0
    if args.command == "clean":
        shutil.rmtree(paths.runs, ignore_errors=True)
        shutil.rmtree(paths.runs_windows, ignore_errors=True)
        return 0
    if args.command == "enter":
        return command_enter(args, paths)
    if args.command == "iso":
        return command_iso(args, paths)
    if args.command == "base":
        return command_base(args, paths)
    if args.command == "golden":
        return command_golden(args, paths)
    return command_test(args, paths)


if __name__ == "__main__":
    sys.exit(main())
