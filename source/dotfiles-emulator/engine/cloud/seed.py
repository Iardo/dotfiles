import subprocess
import tarfile
from pathlib import Path
from typing import Sequence

USER = "tester"
LABEL = "cidata"
SCRIPT = "/usr/local/bin/dotfiles-test.sh"
UNIT = "dotfiles-test.service"
STAGE = "/var/lib/dotfiles-test-upgraded"


def guest_script(host: str, user: str = USER) -> str:
    """What the virtual machine runs: upgrade and reboot, then apply the host, check it and report over the serial line."""
    home = f"/home/{user}"
    return f"""#!/bin/bash
systemctl stop getty@tty1.service
exec > >(tee -a /var/log/dotfiles-test.log /dev/ttyS0 /dev/tty1) 2>&1
if [ ! -e {STAGE} ]; then
    echo "TEST upgrade"
    # The cloud image is older than the repositories, a fresh install would already run the newest kernel.
    dnf -y upgrade --refresh
    touch {STAGE}
    systemctl reboot
    exit 0
fi
echo "TEST start, kernel $(uname -r)"
mkdir -p /mnt/seed {home}/dotfiles
mount -o ro /dev/disk/by-label/{LABEL} /mnt/seed
tar -xzf /mnt/seed/repo.tar.gz -C {home}/dotfiles
chown -R {user}:{user} {home}/dotfiles
as_user() {{ sudo -u {user} -H env PYTHONDONTWRITEBYTECODE=1 "$@"; }}
as_user python3 {home}/dotfiles/source/dotfiles-install/bootstrap.py --local {home}/dotfiles --skip-path-check --host {host} --yes
bootstrap=$?
as_user python3 {home}/dotfiles/source/dotfiles-install/main.py plan
plan=$?
echo "RESULT bootstrap=$bootstrap plan=$plan"
# The pipe to the console can still hold lines when the machine goes down, the serial line is written directly.
echo "RESULT bootstrap=$bootstrap plan=$plan" > /dev/ttyS0
sleep 2
poweroff
"""


def user_data(host: str, user: str = USER) -> str:
    script = "\n".join(f"      {line}" if line else "" for line in guest_script(host, user).splitlines())
    return f"""#cloud-config
users:
  - name: {user}
    sudo: ALL=(ALL) NOPASSWD:ALL
    shell: /bin/bash
ssh_pwauth: false
chpasswd:
  expire: false
  users:
    - name: {user}
      password: {user}
      type: text
write_files:
  - path: {SCRIPT}
    permissions: "0755"
    content: |
{script}
  - path: /etc/systemd/system/{UNIT}
    content: |
      [Unit]
      After=network-online.target
      Wants=network-online.target
      [Service]
      Type=oneshot
      ExecStart={SCRIPT}
      TimeoutStartSec=0
      [Install]
      WantedBy=multi-user.target
runcmd:
  - [systemctl, enable, {UNIT}]
  - [systemctl, start, --no-block, {UNIT}]
"""


def meta_data(instance: str) -> str:
    return f"instance-id: {instance}\nlocal-hostname: {instance}\n"


def repo_files(repo: Path) -> list:
    """Every file git knows or would not ignore, so the test sees the work that is not committed yet."""
    result = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, check=True
    )
    return [name for name in result.stdout.decode().split("\0") if name and (repo / name).exists()]


def pack_repo(repo: Path, names: Sequence[str], dest: Path) -> None:
    with tarfile.open(dest, "w:gz") as archive:
        for name in names:
            archive.add(repo / name, arcname=name, recursive=False)


def build_seed(workdir: Path, repo: Path, host: str, instance: str) -> Path:
    """The cidata disk, it carries the cloud-init files and the working tree."""
    folder = workdir / LABEL
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "user-data").write_text(user_data(host))
    (folder / "meta-data").write_text(meta_data(instance))
    pack_repo(repo, repo_files(repo), folder / "repo.tar.gz")

    iso = workdir / "seed.iso"
    subprocess.run(["xorriso", "-as", "mkisofs", "-quiet", "-o", str(iso), "-V", LABEL, "-J", "-r", str(folder)], check=True)
    return iso
