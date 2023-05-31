<p align="center">
    <img src="https://raw.githubusercontent.com/iardo/dotfiles/master/.gitresources/logo-500px.gif" width="80">
    <h2 align="center">Dotfiles</h2>
    <p  align="center">
        <a href="#">Iardo</a> personal system <b><i>configuration files</i></b><br>
        <sub>✨ Automate your machine configuration ✨<sub>
    <p>
    <p  align="center">
        <img src="https://raw.githubusercontent.com/iardo/dotfiles/master/.gitresources/badge-platform-blue.svg?sanitize=true">
    </p>
</p>

Personal configuration files and the installer that rebuilds a machine from them.
Each machine is a manifest in `host/`, and the installer makes the system match it.

## Layout

- `config/app`: the configuration of each app, linked into the home folder.
- `config/etc`: the system files, copied to `/etc` because SELinux does not let services read `/home`.
- `emulator`: tries a host in a throwaway virtual machine, from the installer or from the installer ISO.
- `host`: one folder per machine, with the apps, hardware, system and dev entries it needs.
- `image`: builds the ISO that installs Fedora and then applies a host.
- `release`: versions the repo and prepares a draft release on GitHub with the installer ISO.
- `install`: the installer, its catalog of apps and its tests.
- `static`: fonts and other static files.

## Usage

The installer needs `python3` and `PyYAML`, and it asks for `sudo` only when a command needs it.

```bash
source/install/main.py plan     # shows what differs, exits with 1 when something does
source/install/main.py apply    # asks before it changes anything
```

On a fresh Fedora, `source/install/bootstrap.py` prepares the machine and applies the host.
With the shell aliases loaded, `dotfiles-sync plan` and `dotfiles-sync apply` do the same.
How the catalog and the manifests work is in `source/install/readme.md` and `host/readme.md`, the ISO in `source/image/readme.md`, the virtual machine in `source/emulator/readme.md` and the releases in `source/release/readme.md`.

## Licence

[**The UNLICENCE<sup>©</sup>**](http://unlicense.org/)
