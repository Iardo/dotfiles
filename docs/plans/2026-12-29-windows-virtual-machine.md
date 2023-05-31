---
title: "Windows virtual machine for the module `dotfiles-emulator`"
status: done
date: 2026-12-29
base: 280746a
---

# Windows virtual machine for the module `dotfiles-emulator`

Plan to try the Windows setup in a throwaway virtual machine, as `source/dotfiles-emulator`, the module that tests the installer, already does with Fedora.
Checked on 2026-12-29.

## Context

- `bootstrap.win.bat` takes the host and `--yes`, and it stops on `pause` when it ends.
- `dotfiles-emulator` only knows Fedora, it boots a cloud image and passes the repo with cloud-init.
- `qemu`, `qemu-img`, `swtpm`, `xorriso` and the OVMF firmware with Secure Boot are on the host.
- The host machine has 32 CPUs, 15 GB of memory and 384 GB of free disk.

## Phases

| # | Phase                                 | Status      |
|---|---------------------------------------|-------------|
| 1 | Install Windows without questions     | done        |
| 2 | Run the installer and read the result | done        |
| 3 | Commands                              | done        |
| 4 | The test host                         | done        |
| 5 | The real first run                    | done        |

## Decisions

| Topic      | Decision                                        | Why                                                            |
|------------|-------------------------------------------------|----------------------------------------------------------------|
| Devices    | `q35`, SATA disk and `e1000e` network           | Windows has their drivers, so `virtio-win` is not needed       |
| Elevation  | UAC stays on and elevates without asking        | A prompt would stop the run, and the account keeps both tokens |
| Image      | Windows 11 Enterprise Evaluation 26H2, x64      | Free, no key, activated for 90 days, and it brings `winget`    |
| Test host  | `docs/samples/@test-windows`                    | The run stays short                                            |

- Discarded, trimmed images like `tiny11`, they are modified by third parties.
- Discarded, Windows 11 LTSC, it has no `winget`, which the installer needs.
- The emulator downloads the ISO by itself, from the direct link the [Evaluation Center](https://www.microsoft.com/en-us/evalcenter/download-windows-11-enterprise) publishes, no form is needed.
  - `https://go.microsoft.com/fwlink/?LinkId=2382600&clcid=0x409&culture=en-us&country=us`, 8.2 GB, checked on 2026-12-31.
- Discarded, the consumer ISO of the download page, Microsoft rejects automated requests for its link.

## Rules

- Each new feature of the emulator comes with unit tests, and `run.py test` passes before closing the phase.
- Every tool is Python, the only scripts for the guest are the ones the emulator writes into it.
- The Fedora commands keep working as they do today.

## Phase 1, install Windows without questions

1. Download the ISO to `.cache/emulator/windows/`, only when it is not there yet.
2. Write `autounattend.xml` from Python, with the disk layout, a `tester` account, autologon and no first run screens.
3. Carry it on a second CD made with `xorriso`.
4. Start the machine with Secure Boot and a TPM from `swtpm`.
5. Send a key through the QEMU monitor, to pass the "Press any key to boot from CD" screen.
6. Shut the machine down when the first session is ready, and keep that disk as the base.

Done when the base disk is made with nobody touching the window.

## Phase 2, run the installer and read the result

1. Create a disposable disk on top of the base, with its own copy of the UEFI variables and the TPM state.
2. Pack the working tree on a CD, with the same file list the Fedora run uses.
3. At logon, copy it to `~\works\iardo\software\gitrepo\dotfiles` in the guest.
4. Run `bootstrap.win.bat @test-windows --yes` with an empty input, so `pause` does not wait.
5. Run `main.py plan`.
6. Write `RESULT bootstrap=<code> plan=<code>` to `COM1`, the same line `verdict.py` already reads.
7. Shut the machine down.

Done when `test --host @test-windows` prints a verdict.

## Phase 3, commands

- `enter` opens a kept Windows disk, with its firmware and TPM.
- `test` picks the Windows or the Fedora guest from the `platform` of the host manifest.
- The base disk is rebuilt when it is 80 days old, before the evaluation ends.
- Update the readme of the emulator, and the root readme and its Spanish copy for every new option.
- Update the skill `local-virtual-machine`.

Done when `test` and `enter` work with a Windows host, and the readmes describe them.

## Phase 4, the test host

One entry of each kind the Windows installer has, picked from the lightest ones of the catalog.

- `command`
- `download`
- `extensions` and `merges`, from `app/vscode-test`, `vscode` with a single extension
- `features`, only one that does not need virtualization, `sys/telnet`
- `links`
- `modules`
- `npm`
- `package`
- `setup`, one of them with `admin`

Done when a run ends with `bootstrap ok, plan in sync`.

## Phase 5, the real first run

Today the user downloads the zip and the bootstrap moves the folder to its place, which opens a new console.

1. Extract the tree to `~\Downloads\dotfiles-main` in the guest.
2. Make the guest wait for the new console before it reads the result.
3. Keep its `pause` from blocking the run.

Done when a run that starts in `Downloads` ends like the one of phase 4.

## Notes

### What the virtual machine does not prove

- Hyper-V and WSL2, unless nested virtualization is set up later.
- NVIDIA and other hardware.
- Policies on Home or Pro, Enterprise honors some that those editions ignore.

### Risks

- A Windows run needs about 6 GB of memory, so other programs may have to be closed.
- Each try installs for real, so phases 1 and 2 are the slow ones to debug.
- `winget` may not be ready at the first logon of a new Windows, the guest script may have to wait for it.
