# Hosts

Each folder here describes one machine.
The folder name is the host id, so two machines can share a machine label and still live side by side.
How the manifest is applied is explained in `source/dotfiles-install/readme.md`.

## manifest.yml

- `apps`: the catalog apps this machine needs, as `name` or `name@version`, each one must exist in `source/dotfiles-install/catalog/app`.
- `distribution`: the distribution, `fedora` or `macos`, it picks the package manager and the package names.
- `etc`: system files to copy, they are copied and not linked because SELinux stops services from reading `/home`.
- `exclude`: what to remove after inheriting, by section, with names or patterns like `*-firmware`, an `etc` entry is matched by its path.
- `extends`: the id of another host whose manifest is the starting point, its lists are kept and the ones written here are added.
- `hooks`: named commands, run once after the files that point to them change.
- `hw`, `sys` and `dev`: the entries of those catalog categories this machine needs, one name per line, each one must exist in its folder under `source/dotfiles-install/catalog`.
- `ignore`: patterns of packages that `unlisted` must not show, like the ones a driver builds on the machine.
- `machine_label`: the label of the host in listings, it may repeat across platforms.
- `machine_name`: the static name the machine gets, the one other computers see in the network.
- `shell` (optional): the login shell of the user who runs the installer, like `zsh`. It is set with `usermod` after the packages are installed and applies from the next login.
- `npm`: global npm packages, one name per line, they are not in the catalog, they go in `~/.local` through the `npm` app, so they need no sudo.
- `platform`: `gnu`, `mac` or `win`, used to pick the host automatically and the block of each catalog entry.
  - `etc` works on `gnu` and `mac`, `shell` only on `gnu`, and a host can only be planned and applied on its own platform.

A host id that starts with `@` is only for tests, the installer ISO does not offer it in its menu.

### extends

A host that extends another one gets all its sections, adds its own entries and overrides `machine_label`, `machine_name`, `shell`, `platform` and `distribution` when it writes them.
An `etc` entry replaces the inherited one with the same destination.
`@test-fedora`, in `docs/samples` where the installer also looks for hosts, does not extend the real host, it lists one case of each kind of entry so the virtual machine run stays short, and a new kind of entry needs one case added to it.
A host can extend one that extends another one, and an `exclude` only applies at the level that writes it.

```yaml
extends: iardo-desktop-game-gnu
machine_label: test-fedora
machine_name: test-fedora
exclude:
  hw: ["*"]
  apps: [vscode]
```

### etc entries

- `on_change`: the name of a hook to run when the entry changes.
- `path`: a file or folder under `config/etc`, copied to the same path under `/etc`.
- `src` and `dest`: a file or folder from the repo root and its absolute destination, for files outside `/etc`.

A folder copies the files inside it and never deletes the ones already at the destination.
