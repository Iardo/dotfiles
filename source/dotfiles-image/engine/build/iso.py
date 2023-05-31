import shutil
import subprocess
import tarfile
from pathlib import Path
from typing import Sequence

from engine.build.efi import refresh_efi_partition
from engine.kickstart.render import DIR_MEDIA, KickstartOptions, render

FILES_FIRSTBOOT = ("firstboot.sh", "firstboot.service")
CMDLINE_UNATTENDED = "inst.text console=ttyS0"
TIMEOUT_MENU = ("set timeout=60", "set timeout=1")


def repo_files(repo: Path) -> list:
    """Every file git knows or would not ignore, so the ISO carries the work that is not committed yet."""
    result = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, check=True
    )
    return [name for name in result.stdout.decode().split("\0") if name and (repo / name).exists()]


def pack_repo(repo: Path, names: Sequence[str], dest: Path) -> None:
    with tarfile.open(dest, "w:gz") as archive:
        for name in names:
            archive.add(repo / name, arcname=name, recursive=False)


def stage_media(workdir: Path, repo: Path, files: Path) -> Path:
    """The folder that ends up in the root of the ISO."""
    folder = workdir / DIR_MEDIA
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    pack_repo(repo, repo_files(repo), folder / "tree.tar.gz")
    for name in FILES_FIRSTBOOT:
        shutil.copy(files / name, folder / name)
    return folder


def build_command(kickstart: Path, media: Path, source: Path, dest: Path, unattended: bool) -> list:
    command = ["mkksiso", "--skip-mkefiboot", "--ks", str(kickstart), "-a", str(media)]
    if unattended:
        command += ["-c", CMDLINE_UNATTENDED, "-R", *TIMEOUT_MENU]
    return command + [str(source), str(dest)]


def build_iso(workdir: Path, repo: Path, files: Path, source: Path, dest: Path, options: KickstartOptions) -> Path:
    workdir.mkdir(parents=True, exist_ok=True)
    media = stage_media(workdir, repo, files)
    kickstart = workdir / "ks.cfg"
    kickstart.write_text(render(options))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.unlink(missing_ok=True)
    subprocess.run(build_command(kickstart, media, source, dest, options.unattended), check=True)
    refresh_efi_partition(dest, workdir)
    return dest
