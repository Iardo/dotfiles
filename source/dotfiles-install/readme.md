# Install

Brings a machine in line with its host manifest.
It reads what the host wants, compares it with the machine, and fixes the difference.

## A fresh machine

`bootstrap.py` takes a fresh Fedora from nothing, it only needs `python3` and `sudo`.
It installs `git` and `PyYAML` when they are missing, clones the repo, remembers the host and runs `main.py apply`.
A fresh account already has files like `.bashrc`, so the apply keeps them aside as `.bak` files.

```bash
curl -fsSL https://raw.githubusercontent.com/Iardo/dotfiles/main/source/dotfiles-install/bootstrap.py | python3 - --host iardo-desktop-game-gnu
```

It accepts `--dest` for the clone, `--local` to use a checkout that already exists and `--yes` to skip the questions.
The host it remembers is read from `~/.config/dotfiles/host`, so the next runs do not need `--host`.
`../dotfiles-emulator/readme.md` explains how to try all of this in a virtual machine.
`../dotfiles-image/readme.md` explains how to build an ISO that installs Fedora and then does all of this by itself.

## Commands

- `dotfiles-sync apply --backup`: move real files out of the way instead of skipping them.
- `dotfiles-sync apply --dry-run`: print the commands instead of running them.
- `dotfiles-sync apply --yes`: do not ask before applying, it is the only way to apply without a terminal.
- `dotfiles-sync apply [phase ...]`: make the machine match, it asks before changing anything and for sudo only when a command needs it.
- `dotfiles-sync hardware`: show the firmware that the drivers loaded on this machine can use and the host does not declare, it only looks at the machine it runs on and never installs anything.
- `dotfiles-sync list apps|hw|sys|dev|hosts`: show the entries of a catalog category or the hosts.
- `dotfiles-sync plan [phase ...]`: show what differs, it exits with 1 when something does.
- `dotfiles-sync unlisted`: show the packages installed on the system that the host does not declare, it never removes anything.

Every command accepts `--app NAME` to limit the work to one app, and `-v` also lists what is in place and the entries pulled in by `requires`, as `also needed`.
Without `--app`, the phases are `repos`, `packages`, `sources`, `downloads`, `setup`, `links`, `seeds`, `npm`, `etc`, `services` and `machine`, always in that order.
With `--app`, the host level phases `npm` and `machine` are left out.

## Catalog

One file per entry in a folder per category, shared by every host.
The categories are `app`, `hw`, `sys` and `dev`, and they all have the same keys.
An app can have any mix of these keys, and a file with none of them is allowed.

- `config`: the folder that holds the app files, relative to the repo root, `config/app/<name>` when missing.
- `download`: a single file fetched from a URL, for tools that only publish that.
- `groups`: the groups the user must belong to, they count from the next login.
- `links`: maps a file in that folder to where it is linked, `.` links the whole folder.
- `package`: the package name per distribution, as text, a list, or a mapping with `name` and, optionally, `url` for a package that is in no repository and `weak_deps: false` to skip the extras the package only recommends.
- `repo`: the repositories the packages need, per distribution, they are added before any package is installed.
- `requires`: other catalog entries this one needs, as `category/name`, they are added to the plan and shown as extra.
- `seeds`: like `links`, but the file is copied only when it is missing, for files the app rewrites by itself.
- `services`: systemd units, under `enable`, `start` (enable and run now) and `disable`.
- `setup`: a command that runs once after the packages and downloads, it counts as done when the file named in `creates` exists, for what a package leaves for the user to run.
- `source`: builds the app from git when there is no package for the distribution.

A `*` as the source of a link links every visible file of the folder into the destination folder.
A package for the host distribution is used first, then the source.
An app that has packages only for other distributions is an error.
Numbers and dates in a file must be quoted, or YAML reads them as something other than text.

```yaml
package:
  fedora: neovim

links:
  .: ~/.config/nvim
```

### download

- `bin`: with `unpack`, files under `dest` that are linked into `~/.local/bin`.
- `dest`: where the file ends up, or the folder with `unpack`, `{version}` is replaced in it.
- `extract`: when the URL is an archive, the path of the file inside it to keep, written as the archive stores it, `{version}` is replaced in it, the file ends up in `dest` under any name and `tar` detects the compression.
- `mode`: the permissions, `755` when missing.
- `strip`: with `unpack`, how many leading folders of the archive are dropped, `1` when missing, `0` for an archive that has no top folder.
- `unpack`: for an archive that holds a whole program, it is unpacked into `dest` without its top folder by default, and it cannot be combined with `extract`.
- `url`: the address, `{version}` is replaced in it.
- `version`: the version to fetch, it is not checked after the download.

An app counts as installed when the file exists, so a newer version needs the file removed first.

### repo

A repository has its own file in `source/dotfiles-install/repo/<name>.yml`, with one of these two forms.

- `dest`: the name of the copied file in `/etc/yum.repos.d`, it is `<name>.repo` when missing.
- `file`: a `.repo` file in the same folder, it is copied and the package manager imports its key on the first install.
- `release`: a package installed from a URL that brings the repository, with its `name` and `url`, `{releasever}` is replaced by the Fedora version.

```yaml
file: docker-ce.repo
```

### source

- `bin`: files under the prefix that are linked into `~/.local/bin`, only for the default version.
- `build`: commands run in the checkout, one per line.
- `creates`: a file under the prefix that proves the version is installed.
- `depends`: packages needed to build, per distribution.
- `git`: the repository to fetch.
- `install`: commands run in the checkout, with sudo when the prefix is outside the home folder.
- `prefix`: where one version ends up, `{version}` is replaced in it and `{prefix}` in the commands.
- `version`: the version used when the host does not name one, it is also the git tag, branch or commit to build.
- `versions`: maps a version to the git ref to build, for versions that are not a ref themselves.

## Naming

An app can be a single package or a group of them, and a name that starts with `@` is a group by convention.
In the host manifest a name that starts with `@` must be quoted, because YAML does not allow it bare.

## Versions

Only apps built from source can have several versions, each one lives in its own prefix.
The host lists them as `name@version`, and the first one listed is the one exposed in `~/.local/bin`.
An app listed as `name` uses the default `version` of its catalog file.

```yaml
apps:
  - zig@0.14.0
  - zig@0.13.0
```

## Layout

Only the entry points sit in a root folder, everything else lives in a category folder.

- `bootstrap.py`: takes a fresh machine to the host manifest.
- `catalog`: what the installer knows about each app.
- `engine/config`: loads and validates the host manifests and the catalog.
- `engine/flow`: builds the plan from the host and the catalog, then applies it.
- `engine/globals`: the errors and the paths every other module uses.
- `engine/input`: reads the command line arguments.
- `engine/output`: turns a plan or a list into text.
- `engine/resources`: one class per kind of resource, each knows how to check and apply itself.
- `engine/system`: the package managers and the only place that runs commands, so dry runs and tests have one seam.
- `main.py`: the entry point, it reads the arguments and runs a command.
- `repo`: the repositories that the catalog apps can ask for.
- `tests`: unit tests in `unit` and their helpers in `helpers`, all on a throwaway repo and home.

## Extending

- New kind of resource: add a class in `engine/resources`, a builder in `engine/flow/phases.py` and its name in `PHASE_BUILDERS`.
- New package manager: add a class in `engine/system/manager.py` and map the distribution in `MANAGERS`.
- Tests: run `./run.py test` from the root of the repo, they live in `tests/unit` and their helpers in `tests/helpers`.
