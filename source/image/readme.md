# Installer ISO

Builds an ISO you write to a USB stick: it installs Fedora with the normal installer and, on the first boot, applies a host.
It starts from the official Fedora netinst ISO, so the packages are downloaded during the installation and the machine needs a network.
It needs `lorax` (for `mkksiso`), `xorriso` and `mtools`, and it does not need root.

## Commands

- `./main.py fetch`: download the netinst ISO to `.cache/image` of the repo and check its hash.
- `./main.py build`: add the kickstart and your working tree to it and print where the ISO is.

`build` accepts:

- `--host`: the folder under `host/` to apply, when it is left out the machine shows a menu of hosts on its first boot.
- `--out`: where to write the ISO, default `.cache/image/<host>-installer.iso`, or `.cache/image/fedora-installer.iso` when there is no host, and `unattended` instead of `installer` with `--unattended`.
- `--finish`: `reboot` (default), `poweroff` or `none`, what the machine does when the first boot work ends.
- `--unattended`: answers everything and wipes the first disk, only for a throwaway machine, see below.

## What the ISO does

1. The installer asks for language, keyboard, time zone, disk, user and password, like any Fedora install. The disk is never chosen for you.
2. It installs a minimal system with `git` and `python3-pyyaml`.
3. It leaves your working tree, committed or not, in `/usr/local/share/dotfiles/tree.tar.gz`, without the git history.
4. On the first boot a service unpacks it in `~/dotfiles` of the first user, asks which host to apply when the ISO was built without one, runs `bootstrap.py --local` with it and then `main.py plan`.
5. The service gives that user the sudo permission without a password only while it runs, and then ends with the `--finish` action.

The menu lists the Fedora hosts for a real machine, the ones whose id starts with `@` are for tests and are left out. A single host is chosen without asking.
The user must be an administrator, mark that box in the installer.
The log is `/var/log/dotfiles-firstboot.log`. If something failed, fix it and run `python3 ~/dotfiles/source/install/main.py apply` as that user.

To write it to a USB stick, check the device with `lsblk` first, everything on it is lost:

```
sudo dd if=<iso> of=/dev/sdX bs=4M conv=fsync status=progress
```

## The unattended ISO

`--unattended` is the variant the emulator installs in a virtual machine: user `admin` with password `admin`, the whole disk wiped, no questions.
Never write it to a USB stick of a real machine. The emulator's `iso` command builds it and checks the whole flow.

## Layout

- `engine/build`: packing the tree, the `mkksiso` call and the UEFI image, which `mkksiso` only rebuilds as root.
- `engine/globals`: the paths.
- `engine/kickstart`: the kickstart text.
- `engine/media`: finding, downloading and checking the netinst ISO.
- `files`: the first boot script and its service, copied into the ISO as they are.
- `main.py`: the entry point.
- `test`: unit tests, run them with `./tests.py`.
