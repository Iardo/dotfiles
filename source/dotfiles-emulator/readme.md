# Emulator

Applies a host in a throwaway Fedora or Windows virtual machine, so the installer is tried on a machine that has nothing.
It needs `qemu-kvm`, `qemu-img` and `xorriso`, plus `swtpm` and the OVMF firmware for Windows, and it never touches the real machine.

## Commands

- `./main.py base`: install Windows without questions and keep its disk as the base of the Windows runs, see below.
- `./main.py clean`: delete the files of every previous run.
- `./main.py enter`: boot the disk a run kept, with a window, to look around by hand.
- `./main.py image`: download the Fedora cloud image and check its hash.
- `./main.py golden`: install from the ISO and save the result as a disk for virtual machines, see below.
- `./main.py iso`: install from the installer ISO on an empty disk and check the first boot, see below.
- `./main.py test`: boot a machine, apply a host in it and print the result.

`test` accepts `--host`, `--memory`, `--cpus`, `--timeout` in minutes, `--keep` to keep the disk of the run and `--show` to open a window and watch the machine.
A kept disk is booted again with `enter`, the newest one or the one of `--run`, and delete it yourself or with `clean`.
Its user is `tester` with the password `tester`, a Windows disk logs in by itself.
A host with `platform: win`, like `@test-windows`, runs on the Windows base disk, see below.
The default host is `@test-fedora`, in `docs/samples`, one case of each kind of entry and nothing more, so the run stays short.
It only proves that everything installs, it does not open the apps.

## Windows base disk

`base` downloads the Windows 11 Enterprise Evaluation ISO, about 8 GB and only once, and installs it on an empty 80 GB disk with Secure Boot and a TPM.
Nobody has to answer anything, the machine powers itself off after its first session, and the disk is kept in `.cache/emulator/windows/base`.
The user is `tester` with the password `tester`, and the evaluation lasts 90 days.
It accepts `--memory`, `--cpus`, `--timeout` in minutes and `--show`.

`test --host @test-windows` never writes that base disk.
It makes it first when there is none or it is 80 days old, which deletes the disks kept from the previous base.

1. A disposable disk is created on top of the base, with its own copy of the UEFI variables and the TPM.
2. A CD carries your working tree and the script of the run, which the base starts at logon.
3. The script puts the tree in `~\Downloads\dotfiles-main`, like a downloaded zip, and runs its `bootstrap.win.bat` with `--yes`.
4. The bootstrap moves the folder and goes on in a new window, the script waits for it and answers its `pause`.
5. The script runs `main.py plan`.
6. It reports over the serial line and powers the machine off.

The run leaves `console.log` in `.cache/emulator/windows/runs`.
It has what the first window prints and the result of `plan`, the output of the new window cannot be captured.
`--memory` of `test` and `enter` is 6144 MB by default for Windows.

## How a run goes

1. The cloud image is downloaded once to `.cache/emulator/linux` of the repo and its hash is checked.
2. A disk is created on top of it, so the image is never written.
3. A small disk carries the cloud-init files and your working tree, committed or not, so no push is needed.
4. The machine boots, runs `bootstrap.py` and then `main.py plan`, and reports over the serial line.
5. It powers itself off and the result is read from the console log of the run.

A run passes when the bootstrap and the plan both exit with 0.
The logs are in `.cache/emulator/linux/runs`.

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

`golden` runs the unattended install, cleans the disk with `virt-sysprep` (machine id, SSH host keys, logs, history), compresses it and saves it as `.cache/emulator/linux/<host>-golden.qcow2`.
It is a disk for virtual machines, user `admin` with password `admin`. It does not install a real machine, its initramfs and disk layout are those of the virtual one, for real hardware use the ISO.
Do not boot it directly, make an overlay on top of it named `<host>-overlay.qcow2` and boot that, the golden image stays untouched:

```bash
cd .cache/emulator/linux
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
  --import --disk path=$PWD/.cache/emulator/linux/iardo-desktop-game-gnu-overlay.qcow2,bus=virtio \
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
rm .cache/emulator/linux/iardo-desktop-game-gnu-overlay.qcow2
```

## Layout

- `engine/cloud`: the cloud-init files, the working tree archive and the seed disk.
- `engine/config`: the platform of a host manifest.
- `engine/globals`: the paths.
- `engine/image`: finding, downloading and checking the cloud image and the Windows ISO.
- `engine/result`: reading the result from the console.
- `engine/vm`: the qemu commands and the disposable disk.
- `engine/windows`: the answer file of the unattended Windows install and the CD of a run.
- `main.py`: the entry point.
- `tests`: unit tests, run them with `./run.py test` from the root of the repo.
