# Installer ISO

Builds an ISO you write to a USB stick: it installs Fedora with the normal installer and, on the first boot, applies a host.
It starts from the official Fedora netinst ISO, so the packages are downloaded during the installation and the machine needs a network.
It needs `lorax` (for `mkksiso`), `xorriso` and `mtools`, and it does not need root.

## Commands

- `./main.py fetch`: download the netinst ISO to `.cache/image/linux` of the repo and check its hash.
- `./main.py build`: add the kickstart and your working tree to it and print where the ISO is.

`build` accepts:

- `--host`: the folder under `host/` to apply, when it is left out the machine shows a menu of hosts on its first boot.
- `--out`: where to write the ISO, default `.cache/image/linux/<host>-installer.iso`, or `.cache/image/linux/fedora-installer.iso` when there is no host, and `unattended` instead of `installer` with `--unattended`.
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
The log is `/var/log/dotfiles-firstboot.log`.

## Installing on a real machine

### Write the USB stick

Check the device with `lsblk` first, everything on it is lost.
Use the whole disk, like `/dev/sdX`, never a partition, and run these from this folder.

```
sudo wipefs -a /dev/sdX
sudo dd if=<iso> of=/dev/sdX bs=4M conv=fsync status=progress
sudo cmp -n $(stat -c%s <iso>) <iso> /dev/sdX && echo OK
```

If `OK` does not show, the write failed, try again or use another stick.

### Install

1. Plug in the network cable, the packages are downloaded during the installation and the first boot.
2. Boot the stick from the boot menu of the BIOS and choose `Install Fedora`.
3. Answer the installer, and mark the user as an administrator. It does not ask for a host yet.
4. When it ends, reboot and remove the stick.
5. On the first boot, before the login, type the number of your host at `Host for this machine, type its number:`.
6. Wait without turning it off, it can take a long time, and with the default `--finish` it reboots by itself.

### If something fails

- No list of hosts on the first boot, log in, with `Ctrl+Alt+F2` if the screen is unclear, and check the service.
  ```
  systemctl status dotfiles-firstboot
  sudo cat /var/log/dotfiles-firstboot.log
  ```
- The host was applied with errors, the service does not run again, fix the cause and run this as your user.
  ```
  python3 ~/dotfiles/source/dotfiles-install/main.py apply
  ```

### HP EliteDesk 800 G2 DM

- Choose the host `iardo-elitedesk`, the desktop hosts bring NVIDIA packages this machine does not need.
- Press `Esc` at power on, open the boot menu, or press `F9`, and choose the `UEFI` entry of the stick.
- Secure boot was off when the stick showed up in the boot menu.
- If the stick does not boot, try these in order.
  - Another USB port, a rear one first.
  - `Boot from file` in the boot menu, then `EFI/BOOT/BOOTX64.EFI` on the stick.
  - Turning legacy support off in the secure boot settings.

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
- `tests`: unit tests, run them with `./run.py test` from the root of the repo.
