---
name: local-virtual-machine
description: Everything about how the emulator, the installer ISO and the golden image work and what they prove.
---

# Local Virtual Machine

- `source/dotfiles-emulator/main.py` runs a host in a throwaway virtual machine and `source/dotfiles-image/main.py` builds the installer ISO, their readmes have the commands, this skill keeps how they work
- Run the emulator commands from the `source/dotfiles-emulator` folder, some paths are relative and fail from anywhere else

## General Rules

- `docs/samples/@test-fedora` is lean, one case of each kind of entry, a new kind of entry gets one case and heavy entries that prove nothing new stay out
- The ISO and the golden image apply the real host `iardo-desktop-game-gnu`, with everything
- The virtual machine only proves the install works, the early load of the NVIDIA driver and the hardware firmware can only be checked on a real machine

## Specialized Rules

### Golden image

- It is the unattended install cleaned with `virt-sysprep` and compressed, saved as `.cache/emulator/<host>-golden.qcow2`
- It is only for virtual machines, its initramfs and disk layout are the virtual ones, never use it for real hardware
- Never boot it directly, make an overlay with `qemu-img create -b`, and run `qemu-img rebase -u` when the golden image is renamed

### Installer ISO

- It starts from the Fedora netinst ISO and adds a kickstart and the working tree with `mkksiso --skip-mkefiboot`, which needs no root
  - `mkksiso` only rebuilds the UEFI image as root, so `source/dotfiles-image/engine/build/efi.py` copies the new boot menus into that partition by hand and runs `implantisomd5`
- The tree is packed from `git ls-files -co --exclude-standard`, so uncommitted files go in and ignored files do not
- The unattended ISO has the user `admin` with the password `admin` and wipes the first disk, it is only for the virtual machine and is never published
- The kickstart `%post --nochroot` copies the files from `/run/install/repo/dotfiles-iso`, and the service `dotfiles-firstboot.service` applies the host on the first boot

### Test run

- The guest does a `dnf upgrade`, reboots, and then applies the host from the unit `dotfiles-test.service`, the file `/var/lib/dotfiles-test-upgraded` marks that the upgrade is done
- The result is the line `RESULT bootstrap=<code> plan=<code>` that the guest writes straight to `/dev/ttyS0`, and the emulator reads it from the serial console
  - The guest must write it directly and sleep 2 seconds before `poweroff`, going through `tee` lost it
