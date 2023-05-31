# Emulator

Applies a host in a throwaway Fedora virtual machine, so the installer is tried on a machine that has nothing.
It needs `qemu-kvm`, `qemu-img` and `xorriso`, and it never touches the real machine.

## Commands

- `./main.py clean`: delete the files of every previous run.
- `./main.py enter`: boot the disk a run kept, with a window, to look around by hand.
- `./main.py image`: download the Fedora cloud image and check its hash.
- `./main.py golden`: install from the ISO and save the result as a disk for virtual machines, see below.
- `./main.py iso`: install from the installer ISO on an empty disk and check the first boot, see below.
- `./main.py test`: boot a machine, apply a host in it and print the result.

`test` accepts `--host`, `--memory`, `--cpus`, `--timeout` in minutes, `--keep` to keep the disk of the run and `--show` to open a window and watch the machine.
A kept disk is booted again with `enter`, log in as `tester` with the password `tester`, and delete it yourself or with `clean`.
The default host is `@test-fedora`, in `docs/samples`, one case of each kind of entry and nothing more, so the run stays short.
It only proves that everything installs, it does not open the apps.

## How a run goes

1. The cloud image is downloaded once to `.cache/emulator` of the repo and its hash is checked.
2. A disk is created on top of it, so the image is never written.
3. A small disk carries the cloud-init files and your working tree, committed or not, so no push is needed.
4. The machine boots, runs `bootstrap.py` and then `main.py plan`, and reports over the serial line.
5. It powers itself off and the result is read from the console log of the run.

A run passes when the bootstrap and the plan both exit with 0.
The logs are in `.cache/emulator/runs`.

## Installing from the ISO

`iso` builds the unattended variant of the installer ISO (see `image`), boots it with UEFI on an empty 60 GB disk and lets the installer finish.
Then it boots the installed machine without the ISO, the first boot service applies the host and reports over the serial line like `test` does.
It accepts `--host` (default `iardo-desktop-game-gnu`, the real host with everything), `--memory`, `--cpus`, `--timeout`, `--show` and `--keep`.
The installation downloads its packages, so it takes several minutes before the first boot work starts.
The logs are `install.log` and `console.log` in the run folder, the user of a kept disk is `admin` with the password `admin`.

`iso --interactive` builds the ISO that asks its questions, opens a window and waits for you: choose the language, the disk (the empty virtual one), a user marked as administrator and a password.
The machine stops when the installer would reboot, then the installed system boots in the window and its first boot service applies the host.
Nothing is checked in this mode, read `/var/log/dotfiles-firstboot.log` in the machine, the disk is always kept.

## Golden image

`golden` runs the unattended install, cleans the disk with `virt-sysprep` (machine id, SSH host keys, logs, history), compresses it and saves it as `.cache/emulator/<host>-golden.qcow2`.
It is a disk for virtual machines, user `admin` with password `admin`. It does not install a real machine, its initramfs and disk layout are those of the virtual one, for real hardware use the ISO.
Do not boot it directly, make an overlay on top of it named `<host>-overlay.qcow2` and boot that, the golden image stays untouched:

```bash
cd .cache/emulator
qemu-img create -f qcow2 -b iardo-desktop-game-gnu-golden.qcow2 -F qcow2 iardo-desktop-game-gnu-overlay.qcow2 40G
```

An overlay remembers the file name of its base, if you rename the golden image point the overlay at the new name, nothing is copied:

```bash
qemu-img rebase -u -b <new-name> -F qcow2 iardo-desktop-game-gnu-overlay.qcow2
```

To open the overlay in virt-manager, define a machine on it in the user session, no root needed.
It boots with UEFI, user `admin` with password `admin`:

```bash
virt-install --connect qemu:///session \
  --name iardo-desktop-game-gnu \
  --memory 4096 --vcpus 4 \
  --import --disk path=$HOME/works/iardo/software/gitrepo/dotfiles/.cache/emulator/iardo-desktop-game-gnu-overlay.qcow2,bus=virtio \
  --osinfo fedora-unknown \
  --boot uefi \
  --network user \
  --graphics spice
```

`virt-manager --connect qemu:///session` lists it, add that connection first if it does not show up.
If `--osinfo fedora-unknown` fails use `--osinfo detect=on,require=off`.
The machine stays defined after the first `virt-install`, running it again says the disk is already in use.
Start it and open its window with these two commands, they are the ones to keep at hand:

```bash
virsh --connect qemu:///session start iardo-desktop-game-gnu
virt-viewer --connect qemu:///session iardo-desktop-game-gnu
```

Closing the window does not stop the machine, `start` then says the domain is already active and only the second command is needed.
To stop it:

```bash
virsh --connect qemu:///session shutdown iardo-desktop-game-gnu   # like the power button
virsh --connect qemu:///session destroy iardo-desktop-game-gnu    # like pulling the plug, it does not delete anything
virsh --connect qemu:///session list --all                   # the state of every machine
```

If the machine shows only a text console, log in and use `sudo chvt 1` to go to the login screen, no function keys are needed.
virt-manager and virt-viewer also have a "Send key" menu with Ctrl+Alt+F1 to F7.

To start over, delete the machine and the overlay, the golden image is not touched:

```bash
virsh --connect qemu:///session destroy iardo-desktop-game-gnu
virsh --connect qemu:///session undefine iardo-desktop-game-gnu --nvram
rm .cache/emulator/iardo-desktop-game-gnu-overlay.qcow2
```

## Layout

- `engine/cloud`: the cloud-init files, the working tree archive and the seed disk.
- `engine/globals`: the paths.
- `engine/image`: finding, downloading and checking the cloud image.
- `engine/result`: reading the result from the console.
- `engine/vm`: the qemu command and the disposable disk.
- `main.py`: the entry point.
- `tests`: unit tests, run them with `./run.py test` from the root of the repo.
