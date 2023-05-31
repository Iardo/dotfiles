# Changelog

## [Unreleased]

### Features

#### New ones

- `docker`: caps the container logs with the `local` driver, 50 MB in 3 files per container.
- `systemd`: caps the coredumps kept, `MaxUse=1G` and `KeepFree=10G`.

## [1.0.0] - 2026-12-15

Personal dotfiles and provisioning for Fedora.


### Features

#### New ones

- `emulator`: tries a host in a throwaway QEMU virtual machine.
- `image`: an ISO that installs Fedora and then applies a host, it asks for the disk, the user and the password.
- `install`: a declarative installer that brings a machine in line with a host manifest.
