from dataclasses import dataclass

DIR_MEDIA = "dotfiles-iso"
FINISH_VALUES = ("reboot", "poweroff", "none")
PACKAGES_VIRTUAL = ("spice-vdagent", "qemu-guest-agent")


@dataclass(frozen=True)
class KickstartOptions:
    host: str = ""
    finish: str = "reboot"
    unattended: bool = False
    user: str = "admin"
    password: str = "admin"


UNATTENDED = """# Everything is answered and the whole disk is wiped, this is only for a throwaway machine.
text
lang en_US.UTF-8
keyboard us
timezone UTC
rootpw --lock
user --name={user} --password={password} --plaintext --groups=wheel
zerombr
clearpart --all --initlabel
autopart
bootloader --append="console=ttyS0"
poweroff
"""

INTERACTIVE = """# Language, keyboard, time zone, disk, user and password are left out, so the installer asks for them.
# The disk is never chosen here.
"""

TEMPLATE = """# Made by image, do not edit it, build the ISO again.
{answers}
network --bootproto=dhcp --activate
firstboot --disable

%packages
@core
git
tar
python3-pyyaml
{extra}
%end

%post --nochroot --log=/mnt/sysroot/root/ks-copy.log
media=$(ls -d /run/install/repo /run/install/sources/mount-* /run/install/isodir 2>/dev/null | while read -r folder; do
    [ -d "$folder/{media}" ] && echo "$folder/{media}" && break
done)
echo "files come from $media"
install -D -m 644 "$media/tree.tar.gz" /mnt/sysroot/usr/local/share/dotfiles/tree.tar.gz
install -D -m 755 "$media/firstboot.sh" /mnt/sysroot/usr/local/libexec/dotfiles-firstboot
install -D -m 644 "$media/firstboot.service" /mnt/sysroot/etc/systemd/system/dotfiles-firstboot.service
%end

%post --log=/root/ks-enable.log
printf 'HOST=%s\\nFINISH=%s\\nREPORT=%s\\n' '{host}' '{finish}' '{report}' > /etc/dotfiles-firstboot.conf
restorecon -R /usr/local/libexec/dotfiles-firstboot /etc/systemd/system/dotfiles-firstboot.service /usr/local/share/dotfiles
systemctl enable dotfiles-firstboot.service
%end
"""


def render(options: KickstartOptions) -> str:
    if options.finish not in FINISH_VALUES:
        raise ValueError(f"finish must be one of {list(FINISH_VALUES)}")
    answers = UNATTENDED.format(user=options.user, password=options.password) if options.unattended else INTERACTIVE
    extra = "\n".join(PACKAGES_VIRTUAL) if options.unattended else ""
    return TEMPLATE.format(answers=answers.rstrip(), extra=extra, media=DIR_MEDIA, host=options.host, finish=options.finish, report="/dev/ttyS0" if options.unattended else "")
