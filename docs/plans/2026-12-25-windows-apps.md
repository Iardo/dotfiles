---
title: "Windows apps for the host `iardo-desktop-game-win`"
status: in-progress
date: 2026-12-25
base:
---

# Windows apps for the host `iardo-desktop-game-win`

Plan to declare and install the apps of the Windows desktop PC, the host `iardo-desktop-game-win`, with `dotfiles-sync`.
Checked on 2026-12-24 with `winget search`, `winget list` and the GitHub releases.

## Context

- Done: `alacritty`, `git`, `python3`, Developer Mode, `dotfiles-sync`, `config.ini`.
- Installed: phases 1 to 6, `hddscan`, `wincdemu` and the NVIDIA driver included, with one permission for the whole batch. Alacritty on Windows uses the patched font of `scripts/font/patch.py`.
- The engine on Windows can install with winget, link, seed, download, enable Windows features, run silent installers, and install fonts and PowerShell modules. It cannot run a `setup`.
- Toolchain folders are versioned, in `C:\Toolchain\<name>\<version>`, and each version folder or its `bin` is on the `PATH`.
- Desktop apps are versioned the same way in `C:\Program Files\<Name>`, `C:\Toolchain` is for command line and development tools.

## Phases

| # | Phase                      | Status      |
|---|----------------------------|-------------|
| 1 | Fix detection              | done        |
| 2 | Apps winget already covers | done        |
| 3 | Console                    | done        |
| 4 | Windows features           | done        |
| 5 | Downloads and toolchain    | done        |
| 6 | Apps outside winget        | done        |
| 7 | NVIDIA driver              | done        |
| 8 | Settings                   | in-progress |
| 9 | Fresh install              | in-progress |

## Decisions

| Question                                                          | Decision                                            |
|-------------------------------------------------------------------|-----------------------------------------------------|
| `C:\Toolchain` or `D:\toolchain\microsoft`                        | `C:\Toolchain`, set once in the host manifest       |
| Claude Code is installed with its native installer, not by winget | Keep the native one, declare it with a `setup`      |
| Visual Studio edition and workloads                               | Community Insiders, export the workloads to a file  |
| Where `mtag.exe` comes from                                       | https://github.com/tommyo123/mtag                   |
| WinRAR and NanaZip do the same job                                | Keep both, as listed                                |

## Rules

- Add each app as a `win` block of its catalog file, or a new file when the app has none.
- Add it to the manifest in alphabetical order.
- Never reinstall something already on the machine, `plan` must say `ok` before the first `apply`.
- Each new engine feature comes with tests, and `run.py test` passes before closing the phase.

## Phase 1, fix detection

`winget list --id` does not find some apps that are installed, or that are listed under another id.
An `apply` today would try to install them again.

| App         | Proposed id           | What happens today                                  |
|-------------|-----------------------|-----------------------------------------------------|
| claude-code | `Anthropic.ClaudeCode`| Installed natively in `~/.local/bin`                |
| quicklook   | `QL-Win.QuickLook`    | Installed from the Microsoft Store                  |
| sunshine    | `LizardByte.Sunshine` | Not found, a copy lives in `C:\Toolchain`           |
| teracopy    | `CodeSector.TeraCopy` | Not found, only its shell extension shows           |
| wemod       | `WeMod.WeMod`         | Installed as `Wand`, its new name                   |
| winrar      | `RARLab.WinRAR`       | Not found, only its shell extension shows           |

- Add these six entries in this phase, once they are detected.
- Check by hand which of these are really installed.
- Let a `win` package name how to detect it, like the Store id or the name in `winget list`.

Done when `plan` reports the six apps as installed.

## Phase 2, apps winget already covers

No new engine code, only catalog blocks and manifest lines.

| Entry                 | winget id                                  | Installed |
|-----------------------|--------------------------------------------|-----------|
| atuin                 | `Atuinsh.Atuin`                            | no        |
| blender               | `BlenderFoundation.Blender`                | no        |
| btop                  | `aristocratos.btop4win`                    | no        |
| comfyui               | `Comfy.ComfyUI-Desktop`                    | no        |
| cpu-z                 | `CPUID.CPU-Z`                              | no        |
| crystaldiskinfo       | `CrystalDewWorld.CrystalDiskInfo`          | no        |
| discord               | `Discord.Discord`                          | yes       |
| epic-games-launcher   | `EpicGames.EpicGamesLauncher`              | yes       |
| explorer-plus-plus    | `derceg.Explorer++`                        | no        |
| fastcopy              | `FastCopy.FastCopy`                        | yes       |
| fastfetch             | `Fastfetch-cli.Fastfetch`                  | no        |
| flameshot             | `Flameshot.Flameshot`                      | yes       |
| flexasio              | `dechamps.FlexASIO`                        | no        |
| free-download-manager | `SoftDeluxe.FreeDownloadManager`           | yes       |
| furmark               | `Geeks3D.FurMark.2`                        | no        |
| gallery-dl            | `mikf.gallery-dl`                          | no        |
| godot                 | `GodotEngine.GodotEngine`                  | no        |
| icaros                | `Xanashi.Icaros`                           | yes       |
| imagemagick           | `ImageMagick.ImageMagick`                  | yes       |
| imgbrd-grabber        | `Bionus.Imgbrd-Grabber`                    | no        |
| lazygit               | `JesseDuffield.lazygit`                    | no        |
| librehardwaremonitor  | `LibreHardwareMonitor.LibreHardwareMonitor`| no        |
| lite-xl               | `LiteXLTeam.LiteXL`                        | no        |
| nanazip               | `M2Team.NanaZip`                           | no        |
| nodejs                | `OpenJS.NodeJS.24`                         | yes       |
| nvim                  | `Neovim.Neovim`                            | no        |
| ohmyposh              | `JanDeDobbeleer.OhMyPosh`                  | no        |
| onlyoffice            | `ONLYOFFICE.DesktopEditors`                | yes       |
| opencode              | `Anomaly.OpenCode`                         | no        |
| sysinternals          | `msstore/9P7KNL5RWT25`                     | no        |
| steam                 | `Valve.Steam`                              | yes       |
| unity-hub             | `Unity.UnityHub`                           | no        |
| visual-studio         | `Microsoft.VisualStudio.Community.Insiders`| yes       |
| vortex                | `NexusMods.Vortex`                         | yes       |
| vscode                | `Microsoft.VisualStudioCode`               | yes       |
| windirstat            | `WinDirStat.WinDirStat`                    | yes       |
| windows-terminal-win  | `Microsoft.WindowsTerminal`                | yes       |
| xnviewmp              | `XnSoft.XnViewMP`                          | yes       |
| zellij                | `Zellij.Zellij`                            | no        |

- `godot` is a `dev` entry, `unity-hub` is a new one, the Unity editor is installed from the Hub.
- Ask for administrator rights once for the whole `packages` phase, not once per installer.
- Treat "already installed" and "reboot required" exit codes of winget as success.

### Languages, debugging and decompilation

All are `dev` entries, and only `cmake` is installed on the machine.

| Entry    | winget id                                                     |
|----------|---------------------------------------------------------------|
| cmake    | Toolchain folder, see phase 5                                 |
| cpp      | `LLVM.LLVM`, `Ninja-build.Ninja`, `Cppcheck.Cppcheck`, `mesonbuild.meson`, `BrechtSanders.WinLibs.POSIX.UCRT` |
| cutter   | `Rizin.Cutter`                                                |
| gdb      | `BrechtSanders.WinLibs.POSIX.UCRT`                            |
| iaito    | `RadareOrg.iaito`                                             |
| ilspy    | `icsharpcode.ILSpy`                                           |
| imhex    | `WerWolv.ImHex`                                               |
| llvm     | `LLVM.LLVM`                                                   |
| lua      | `DEVCOM.Lua`                                                  |
| make     | `ezwinports.make`                                             |
| nasm     | `NASM.NASM`                                                   |
| odin     | `odin-lang.Odin`                                              |
| openjdk  | `EclipseAdoptium.Temurin.21.JDK`, needed by ghidra            |
| radare2  | `RadareOrg.Radare2`                                           |
| raddbg   | `EpicGames.RADDebugger`                                       |
| rizin    | `Rizin.Rizin`                                                 |
| rust     | `Rustlang.Rustup`                                             |
| windbg   | `Microsoft.WinDbg`                                            |
| x64dbg   | `x64dbg.x64dbg`                                               |
| zig      | `zig.zig`                                                     |

- C and C++ use MSVC from `visual-studio`, with the workload for desktop development with C++, and also clang and gcc.
- `odin` and `rust` link with MSVC, and `rust` installs its stable toolchain with `rustup`.
- WinLibs brings gcc, gdb and `mingw32-make`, LLVM brings clangd, clang-tidy and lldb.
- `cmake` and `make` are new catalog entries, `bear`, `gtk3-devel` and `perf` of the Linux entry are left out.
- `ghidra` is in phase 5, it is not on winget.
- `ilspy`, `windbg` and `x64dbg` are new catalog entries, only for Windows.

### Games, art and sound

None is installed on the machine.

| Entry             | List | winget id                          |
|-------------------|------|------------------------------------|
| audacity          | app  | `Audacity.Audacity`                |
| bitwig-studio     | app  | `bitwig.bitwig`                    |
| clip-studio-paint | app  | `Celsys.ClipStudioPaint`           |
| dxc               | dev  | `Microsoft.DirectX.ShaderCompiler` |
| freecad           | app  | `FreeCAD.FreeCAD`                  |
| glsl              | dev  | `KhronosGroup.VulkanSDK`           |
| krita             | app  | `KDE.Krita`                        |
| love              | dev  | `Love2d.Love2d`                    |
| musescore         | app  | `Musescore.Musescore`              |
| pix               | dev  | `Microsoft.PIX`                    |
| renderdoc         | dev  | `BaldurKarlsson.RenderDoc`         |
| tiled             | dev  | `Tiled.Tiled`                      |
| tracy             | dev  | `wolfpld.tracy`                    |
| vulkan            | dev  | `KhronosGroup.VulkanSDK`           |

- `bitwig-studio` and `clip-studio-paint` need their license activated by hand, Clip Studio PRO is one of those licenses.
- `dxc`, `freecad`, `glsl`, `love` and `vulkan` are already in the catalog and only need a `win` block.
- Git LFS needs no entry, `Git.Git` already brings it.
- `libresprite` is in phase 6, it is not on winget.

Done when every entry of the tables is installed by `apply`.

## Phase 3, console

`zsh` has no native Windows build, so PowerShell 7 gets the same features, and `zsh` itself comes with WSL in phase 4.

| What `zsh` has                 | In PowerShell 7                                   |
|--------------------------------|---------------------------------------------------|
| Aliases and functions          | Ported to a profile in `config/app/powershell`    |
| Completion                     | `PSReadLine`, with a menu on `Tab`                |
| `fzf`                          | `junegunn.fzf` and the `PSFzf` module             |
| Git in the prompt and commands | `posh-git` module                                 |
| History                        | `atuin init powershell`, with its current config  |
| Prompt                         | `oh-my-posh` with `config/app/ohmyposh`           |
| Suggestions and highlighting   | `PSReadLine`, already included                    |

- New `powershell` entry, `Microsoft.PowerShell`, that links the profile to `~/Documents/PowerShell`.
- The engine installs the PowerShell modules, with pinned versions.
- Make PowerShell 7 the default profile of Windows Terminal.
- `fonts` gets a `win` block that installs `static/font` for the user.
  - The main font is Iosevka Custom, already installed.
  - Icons come only from `nerdfont-symbols-regular.ttf`, Alacritty takes them from the patched font.
  - Set it as the fallback in Windows Terminal, and check how Alacritty finds it, it has no fallback setting.

Done when PowerShell 7 has each feature of the table.

## Phase 4, Windows features

New `features` phase that runs elevated, with a restart notice. All were already enabled on this machine.

| Entry   | How                                                               |
|---------|-------------------------------------------------------------------|
| hyper-v | `Enable-WindowsOptionalFeature`, feature `Microsoft-Hyper-V-All`  |
| wsl2    | Feature `VirtualMachinePlatform` and winget `Microsoft.WSL`       |

Done when `hyper-v` and `wsl2` are enabled.

## Phase 5, downloads and toolchain

Bring `download` to Windows, written in Python since `chmod`, `mv` and `unzip` are not there.

- Fetch, check, unpack `zip` and `tar.gz`, and keep several versions side by side.
- Add the folder of the active version to the user `PATH`, and remove the one of the older version.
- Adopt the folders that already exist, without downloading them again.

| Entry     | Version on the machine  | Source                                   |
|-----------|-------------------------|------------------------------------------|
| cmake     | 4.4.3                   | `Kitware/CMake` release zip              |
| ffmpeg    | 5.1 and 6.1             | `BtbN` builds                            |
| ffprobe   | 6.1                     | Same archive as ffmpeg                   |
| ghidra    | 12.2, new               | `NationalSecurityAgency/ghidra` zip      |
| mpv       | 20260307-git            | `shinchiro` builds, `7z` archive         |
| mtag      | 1.0.2, in `D:`          | `tommyo123/mtag` on GitHub               |
| mutagen   | 0.18.1, new             | `mutagen-io/mutagen` release `tar.gz`    |
| playdate  | 2.7.6, in `D:`          | winget `Panic.PlaydateSDK` has 3.0.6     |
| sunshine  | 2026.914.233613         | `LizardByte/Sunshine` release            |
| typst     | 0.15.1                  | `typst/typst` release zip                |
| vigil-tui | 1.0.0 to confirm        | `GIN-SYSTEMS/vigil-tui`, needs `pip`     |
| yt-dlp    | 2026.03.17              | `yt-dlp/yt-dlp` single exe               |
| zrok      | 2.0.1, in `D:`          | `openziti/zrok` release `tar.gz`         |

- `mpv` publishes `7z`, unpack it with NanaZip from phase 2.
- `ffprobe` has no entry, it comes with `ffmpeg`.
- `mpv` and `playdate` take their latest version, the folders on the machine were only examples.
- `vigil-tui` installs with a `setup` and a virtual environment, its command is `vigil`.

Done when every entry is unpacked and its folder is on the `PATH`.

## Phase 6, apps outside winget

Uses the downloads of phase 5, plus a way to run a silent installer once.

| Entry           | Source                        | Kind                       |
|-----------------|-------------------------------|----------------------------|
| hddscan         | hddscan.com                   | zip                        |
| kestrel         | `semiloker/Kestrel`           | zip                        |
| libvirtualhid   | `LizardByte/libvirtualhid`    | msi driver, installed      |
| libresprite     | `LibreSprite/LibreSprite`     | zip                        |
| locale-emulator | `xupefei/Locale-Emulator`     | zip                        |
| pegasus         | `mmatyas/pegasus-frontend`    | zip, weekly builds         |
| translumo       | `ramjke/Translumo`            | zip                        |
| wincdemu        | `sysprogs/WinCDEmu`           | exe installer with driver  |

- An installer is a `download` with `args` and `creates`, it only runs when that file is missing.
- `hddscan`, `kestrel` and `pegasus` also have older manual copies in `C:\Program Files`.
- `libvirtualhid` was already installed, in the same version.
- `wincdemu` asks to trust its driver.

Done when every entry of the table is installed.

## Phase 7, NVIDIA driver (RTX 5070)

- winget has no driver package, the machine has 616.64.
- `hw/nvidia` gets a `win` block that downloads the pinned Game Ready installer, 621.47, and runs it silently.
- It only runs when the installed version is older, and it asks for a restart.
- Installed, `nvidia-smi` shows it.

Done when `nvidia-smi` shows the pinned driver or a newer one.

## Phase 8, settings

Only after each app installs well, link the files of `config/app` to their Windows paths.

| App              | Windows path                                |
|------------------|---------------------------------------------|
| atuin            | `~/.config/atuin/config.toml`               |
| flameshot        | `~/AppData/Roaming/flameshot/flameshot.ini` |
| git              | `~/.gitconfig`, keep the `safe.directory`   |
| lite-xl          | `~/.config/lite-xl`                         |
| mpv              | `~/AppData/Roaming/mpv`                     |
| nvim             | `~/AppData/Local/nvim`                      |
| ohmyposh         | Loaded from the profile of phase 3          |
| vscode           | `~/AppData/Roaming/Code/User`               |
| windows-terminal-win | `LocalState/settings.json` of the package   |
| zellij           | `~/AppData/Roaming/Zellij/config`           |

- Done: `lite-xl`, `mpv`, `nvim` and `zellij` are linked, `atuin`, `ohmyposh` and `windows-terminal-win` were already.
- `git` is linked, what belongs to one machine goes in `~/.gitconfig_local`.
- `flameshot` gets its file copied on install, so it keeps what is changed from its interface, and `vscode` generates `settings.json` under `merges`.
- `flameshot` takes `Win+Shift+S` while it runs, with a delay of 1 second.
- The quake console of `zellij` uses the colors of Alacritty.
- `git` also needs `delta` (`dandavison.delta`).
- Review each file first, some have Linux paths or commands.

Done when every file of the table is linked or copied, and its app reads it.

## Phase 9, fresh install

1. Run `bootstrap.win.bat` on a new Windows.
2. Restart, then run `plan`.

Done when a new Windows gets every entry and `plan` reports everything as `ok`.

## Pending

| Item                                                 | Why                                                                    |
|------------------------------------------------------|------------------------------------------------------------------------|
| Check `Win+Shift+S` with `flameshot` closed          | Phase 8, not tried yet                                                 |
| Run a fresh install from start to end with no errors | Phase 9, the last runs had errors and their fixes were not tried again |
## Notes

### Desktop

- `komorebi` and `zebar` copy the i3 desktop, see the skill `local-windows-desktop`. GlazeWM and `yasb` were dropped, their config stays in the repo.
- Decided:
  - The `Zebar` tray stays, close `Zebar` to drag icons onto the Windows taskbar.
  - Without `flameshot` running, `Win+Shift+S` opens the capture of Windows, which is fine.

### Start menu

- `static/scripts/windows-start-menu.py` puts every program at the top level of the start menu.
- The catalog entry `sys/start-menu` runs it in `apply`, while there is something to move.
