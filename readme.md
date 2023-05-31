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

- [Fedora](https://fedoraproject.org/)
- [Python 3](https://www.python.org/)
- [PyYAML](https://pyyaml.org/)

## Setup

On a fresh Fedora, this prepares the machine and applies the host.

```sh
source/dotfiles-install/bootstrap.py
```

## Usage

```sh
./run.py plan     # shows what differs from the host
./run.py apply    # fixes it, asks before it changes anything
./run.py test     # runs the tests of every module
```

With the shell aliases loaded, `dotfiles-sync plan` and `dotfiles-sync apply` also sync the specs and Bruno profiles.

---

## Documentation

- The installer and its catalog: [source/dotfiles-install/readme.md](source/dotfiles-install/readme.md)
- The host manifests: [host/readme.md](host/readme.md)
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
