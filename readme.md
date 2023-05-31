<p align="center">
    <img src=".github/resources/logos/logo-500px.gif" width="80">
    <h2 align="center">Dotfiles</h2>
    <p  align="center">
        <a href="#">Iardo</a> personal system <b><i>configuration files</i></b><br>
        <sub>✨ Automate your machine configuration ✨<sub>
    <p>
    <p  align="center">
        <img src=".github/resources/badges/badge-platform-blue.svg">
    </p>
</p>

Personal configuration files and the installer that rebuilds a machine from them.
Each machine is a manifest in `host/`, and the installer makes the system match it.

## Requirements

- [Fedora](https://fedoraproject.org/), macOS on Apple Silicon or Windows.
- Nothing else, the setup installs what it needs.

## Setup

On a new machine, download the repo with [Download ZIP](https://github.com/Iardo/dotfiles/archive/refs/heads/main.zip) and extract it.
Run the commands of your system inside the extracted folder, with your own user, not as root on Fedora or macOS.
The setup only runs from `~/works/iardo/software/gitrepo/dotfiles` and asks to move the folder there.
From any other folder it asks to move the folder there, answering no installs nothing.

The command of your system takes these options, the `.bat` takes the host first and the options after it.

| Option              | What it does                                                       |
|---------------------|--------------------------------------------------------------------|
| `--dest <folder>`   | Sets where the repo stays, instead of the folder above             |
| `--host <name>`     | The folder under `host/` to apply, it is remembered                |
| `--local <folder>`  | Uses that folder as the repo                                       |
| `--repo <url>`      | Where to clone from, only when the script is piped from `curl`     |
| `--skip-path-check` | Runs from where the folder is, without moving it                   |
| `-y`, `--yes`       | Does not ask before moving, installing or applying                 |

### Fedora

```sh
python3 source/dotfiles-install/bootstrap.py --host iardo-desktop-game-gnu
```

### macOS

The first command installs Python and git from Apple, wait for it to finish.

```sh
xcode-select --install
python3 source/dotfiles-install/bootstrap.py --host iardo-macmini
```

### Windows

Double click `source\dotfiles-install\bootstrap.win.bat`, or run it from a terminal.

```bat
source\dotfiles-install\bootstrap.win.bat iardo-desktop-game-win
```

- If Windows says it protected your PC, open `More info` and pick `Run anyway`.
- If `winget` is not found, update `App Installer` from the Microsoft Store.
- A host with `autologon` opens a window that asks for your password once, for a Microsoft account it is not the PIN. From then on the machine signs in by itself, so anyone who turns it on is in your account.
- A host with `boot-order` keeps Fedora first in the firmware, Windows updates move it. When an update leaves Windows first, it starts once and the next reboot goes to GRUB again.
- A host with `github-repos` needs the SSH keys in `~/.ssh` and one `gh auth login`, without it the private repositories are not cloned. Run the setup again after it.

## Usage

```sh
./run.py plan     # shows what differs from the host
./run.py apply    # fixes it, asks before it changes anything
./run.py test     # runs the tests of every module
```

`plan` and `apply` take these options.

| Option          | What it does                                                   |
|-----------------|----------------------------------------------------------------|
| `<phase ...>`   | Only those phases, `apply links` for example                   |
| `--app <name>`  | Only that app, it can be repeated                              |
| `--backup`      | Only `apply`, keeps real files aside as `.bak` before linking  |
| `--dry-run`     | Only `apply`, prints the commands without running them         |
| `--host <name>` | Another host than the one remembered                           |
| `-v`            | Also lists what is already in place                            |
| `-y`, `--yes`   | Only `apply`, does not ask before applying                     |

The other commands are in the [installer readme](source/dotfiles-install/readme.md).

With the shell aliases loaded, `dotfiles-sync plan` and `dotfiles-sync apply` also sync the specs and Bruno profiles.

### Pending work

`tasks.py`, on the `PATH` with the shell config, lists what is left to do in the repository you are in.
It reads `docs/plans`, `docs/specs` and `docs/todo.md`, so it works in any repository with those.

| Option        | What it does                                    |
|---------------|-------------------------------------------------|
| `<path>`      | A folder of another repository, not the current |
| `-a`, `--all` | Also lists what is done or archived             |

### Repos behind their remote
`repos-check`, loaded by the PowerShell and zsh config, lists the repos of `~/works` behind their remote or rewritten there.
Entering a repo in the shell checks that one alone. The zsh part is not tested yet.

| Option          | What it does                                            |
|-----------------|---------------------------------------------------------|
| `--all`         | Also lists the repos that are up to date                |
| `--here`        | Only the repo of the current folder, quiet when current |
| `--no-fetch`    | Compares with the last fetch, without the network       |
| `--root <path>` | Another folder to scan than `~/works`                   |
| `--update`      | Fast forwards, and asks before every `git reset --hard` |

---

## Documentation

- The installer and its catalog: [source/dotfiles-install/readme.md](source/dotfiles-install/readme.md)
- The host manifests: [host/readme.md](host/readme.md)
- Runbooks, what to do when something fails: [docs/runbooks](docs/runbooks)
- Infisical machine identity: [docs/guides/infisical-machine-identity.md](docs/guides/infisical-machine-identity.md)
- Troubleshooting: [docs/guides/troubleshooting.md](docs/guides/troubleshooting.md)

## Modules

| Module | Description |
| ----- | ------ |
| [core](source/dotfiles-core/readme.md) | Code shared by the modules. |
| [emulator](source/dotfiles-emulator/readme.md) | Tries a host in a throwaway virtual machine. |
| [image](source/dotfiles-image/readme.md) | Builds the ISO that installs Fedora and applies a host. |
| [install](source/dotfiles-install/readme.md) | The installer and its catalog of apps. |
| [release](source/dotfiles-release/readme.md) | Versions the repo and drafts the GitHub release. |
| [sync](source/dotfiles-sync/readme.md) | Links the specs and Bruno profiles. |

## Version

- Current number in [version](version).
- Changes in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT License](LICENSE)

Third party components keep their own licenses, see [licenses/](licenses/).
