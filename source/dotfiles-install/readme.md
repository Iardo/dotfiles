# Install

Brings a machine in line with its host manifest.
It reads what the host wants, compares it with the machine, and fixes the difference.

## A fresh machine

`bootstrap.py` takes a fresh Fedora from nothing, it only needs `python3` and `sudo`.
It installs `git` and `PyYAML` when they are missing, remembers the host and runs `main.py apply`.
The setup only runs from `~/works/iardo/software/gitrepo/dotfiles`, the configs link to it there.
From any other folder `bootstrap.py` asks to move it, on Windows the setup then goes on in a new window.
Answering no installs nothing, and a folder that was already in that place is kept as `dotfiles.bak-<date>`.
`--skip-path-check` runs from where the folder is, for another place or a test.
Piped from the internet it has no folder, so it clones the repo there.
A fresh account already has files like `.bashrc`, so the apply keeps them aside as `.bak` files.

```bash
curl -fsSL https://raw.githubusercontent.com/Iardo/dotfiles/main/source/dotfiles-install/bootstrap.py | python3 - --host iardo-desktop-game-gnu
```

`bootstrap.py` takes these options, on Windows `bootstrap.win.bat` takes the host first and the options after it.

| Option              | What it does                                                   |
|---------------------|----------------------------------------------------------------|
| `--dest <folder>`   | Sets where the repo stays                                      |
| `--host <name>`     | The folder under `host/` to apply, it is remembered            |
| `--local <folder>`  | Uses that folder as the repo                                   |
| `--repo <url>`      | Where to clone from, only when the script is piped from `curl` |
| `--skip-path-check` | Runs from where the folder is, without moving it               |
| `-y`, `--yes`       | Does not ask before moving, installing or applying             |

The virtual machine and the installer ISO pass `--skip-path-check`, their repo is in `~/dotfiles`.
The host and the folder of the repo are kept in `~/.config/dotfiles/config.ini`, so the next runs do not need `--host`.
`apply` writes the repo, and the host when it has `--host`, the shell functions like `dotfiles-sync` read the repo from there.
`../dotfiles-emulator/readme.md` explains how to try all of this in a virtual machine.
`../dotfiles-image/readme.md` explains how to build an ISO that installs Fedora and then does all of this by itself.

### macOS

On Apple Silicon `bootstrap.py` installs Homebrew, keeps PyYAML in `~/.local/share/dotfiles/venv` and runs `main.py apply` with it.
A new Mac has no `python3` until the command line tools are there, so install them first.

```bash
xcode-select --install
curl -fsSL https://raw.githubusercontent.com/Iardo/dotfiles/main/source/dotfiles-install/bootstrap.py | python3 - --host iardo-macmini
```

The later runs use the Python of that venv.

```bash
~/.local/share/dotfiles/venv/bin/python source/dotfiles-install/main.py plan
```

On macOS the packages are Homebrew formulae under the `macos` distribution, `services`, `groups`, `repo`, `shell` and `hardware` only work on Fedora, and a service is a LaunchDaemon plist listed in `etc`.

### Windows

On a new Windows download the repo and run `bootstrap.win.bat`, it needs nothing installed and no script execution enabled.
It installs Python with winget and runs the `bootstrap.py` next to it, a normal terminal is enough.
From a terminal run as administrator it goes on with those rights, an app that refuses them may fail.
The root readme has the steps.
`bootstrap.py` installs PyYAML with `pip` when it is missing and runs `main.py apply`, git comes later as an app of the host.

After the first apply the installer is the `dotfiles-sync` command, the `command` phase puts it in `~/.local/bin`.

Windows only lets a normal user create symlinks with Developer Mode on, the `developer` phase turns it on once and Windows asks for administrator rights.

When Windows is not activated, the `machine` phase shows it and `apply` opens the activation page of Settings.
The installer never activates Windows.

## Commands

- `dotfiles-sync apply --backup`: move real files out of the way instead of skipping them.
- `dotfiles-sync apply --dry-run`: print the commands instead of running them, and what it would link or copy, nothing changes.
- `dotfiles-sync apply --host NAME`: use that host instead of the remembered one, `plan` takes it too.
- `dotfiles-sync apply --yes`: do not ask before applying, it is the only way to apply without a terminal.
- `dotfiles-sync apply [phase ...]`: make the machine match, it asks before changing anything and for sudo only when a command needs it.
- `dotfiles-sync hardware`: show the firmware that the drivers loaded on this machine can use and the host does not declare, it only looks at the machine it runs on and never installs anything.
- `dotfiles-sync list apps|hw|sys|dev|hosts`: show the entries of a catalog category or the hosts.
- `dotfiles-sync plan [phase ...]`: show what differs, it exits with 1 when something does.
- `dotfiles-sync unlisted`: show what is on the machine that the host does not declare, like old versions in `C:/Toolchain` or extensions of VS Code, it never removes anything. `apply` ends with it.

Every command accepts `--app NAME` to limit the work to one app, and `-v` also lists what is in place and the entries pulled in by `requires`, as `also needed`.
Without `--app`, the phases are `repos`, `developer`, `prepare`, `packages`, `portables`, `features`, `sources`, `downloads`, `setup`, `extensions`, `modules`, `command`, `links`, `merges`, `seeds`, `fonts`, `npm`, `etc`, `services`, `machine` and `path`, always in that order.
With `--app`, the host level phases `command`, `npm` and `machine` are left out.

## Catalog

One file per entry in a folder per category, shared by every host.
The categories are `app`, `hw`, `sys` and `dev`, and they all have the same keys.

An entry has one block per platform it supports, named like the `platform` of a host, `gnu`, `mac` or `win`.
A host that lists an entry without the block of its platform is an error, and nothing is changed.
A block that only needs what is shared is written as `{}`.

```yaml
# Shared by every platform below.
links:
  .gitconfig: ~/.gitconfig

gnu:
  package:
    fedora: git
mac:
  package:
    macos: git
```

These keys can sit outside the blocks, `links`, `seeds` and `requires` are added to what each block has.

- `config`: the folder that holds the app files, relative to the repo root, `config/app/<name>` when missing.
- `links`, `requires` and `seeds`: see below, only the ones that are true on every platform of the entry.

Each block takes the keys its platform can honor, another key is an error.

| Key        | `gnu` | `mac` | `win` | What it is                                                                                       |
| ---------- | ----- | ----- | ----- | ------------------------------------------------------------------------------------------------ |
| `download` | yes   | yes   | no    | A single file fetched from a URL, for tools that only publish that                               |
| `groups`   | yes   | no    | no    | The groups the user must belong to, they count from the next login                               |
| `links`    | yes   | yes   | yes   | Maps a file in the config folder to where it is linked, `.` links the whole folder               |
| `package`  | yes   | yes   | yes   | The package name per distribution, as text, a list, or a mapping with `name`, `creates`, `listed_as`, `url`, `weak_deps` |
| `repo`     | yes   | no    | no    | The repositories the packages need, they are added before any package is installed               |
| `requires` | yes   | yes   | yes   | Other catalog entries this one needs, as `category/name`, they are shown as extra                |
| `merges`   | yes   | no    | yes   | Generates a JSON file from a shared one and the one of the system, `dest: [shared, system]`      |
| `seeds`    | yes   | yes   | yes   | Like `links`, but the file is copied only when it is missing                                     |
| `services` | yes   | no    | no    | systemd units, under `enable`, `start` (enable and run now) and `disable`                        |
| `setup`    | yes   | yes   | yes   | A command, done when the file in `creates` exists or the command in `unless` succeeds, `{repo}` is the repo                     |
| `source`   | yes   | yes   | no    | Builds the app from git when there is no package for the distribution                            |

A link points to the file in the repo, so its content is the same everywhere.
The files of `merges`, `seeds` and `etc` are written, and `@HOME@`, `@REPO@` and `@USER@` in them become the values of the machine.

The distributions are `fedora` in `gnu`, `macos` in `mac` and `windows` in `win`.
`url` and `weak_deps` are for Fedora, a package in no repository has a `url` and `weak_deps: false` skips the extras it only recommends.
On Windows the engine can install with winget, link and seed, `package` takes the exact winget id or `msstore/<id>` for the Microsoft Store, and links need Developer Mode, which the installer turns on.
`creates` is a file that means the package is installed, for installers that do not register themselves.
Windows asks for administrator rights once, one window with them stays open and runs everything that needs them.
An app that only installs for the user is tried again outside that window, its installer may ask on its own.
Something that fails does not stop the rest, `apply` lists the failures at the end.
A package with `override` passes those options to its installer, and `close` is the process of an app the installer starts, which is closed after installing.
A `setup` with `admin: true` runs with administrator rights.
A `setup` runs after the setups of what its app `requires`.
A `setup` with `unless` needs a `description`, the plan shows it instead of the command.
A `setup` with `early: true` runs in the `prepare` phase, before the packages, when one fails nothing else is applied.
The `extensions` of an entry are VS Code extensions, an id of the marketplace, `id@version` to pin it, or the path of a `.vsix` file, which waits while the file is not there.

On Windows the `portables` phase links the portable programs that winget left in the `PATH` with their own folder, which makes it too long.
Past about 4095 characters Windows drops the `PATH` of the user without saying it, the last phase, `path`, fails from 3800 on.
A new Windows has not fetched every root certificate yet, a `download` that Python rejects for that is tried with the `curl` of Windows.
When winget cannot download a package, or the file is not the one it expects, an older version is tried.
A package with `fallback` is then installed from the `url` of its maker, only when the file is signed by `publisher`.
`listed_as` is the name `winget list` shows for an app installed by other means, so it is not installed twice.
On Windows a `download` needs `sha256`, goes to a folder per version and its `bin` folders are added to the `PATH`, `features` lists Windows features, which need a restart, `modules` maps a PowerShell module to its version, and `fonts` lists file patterns of the config folder to install for the user.
A Windows `setup` command runs in PowerShell.

A Windows download can be a `.7z`, `.msi`, `.tar` or `.zip`, the files of an `.msi` are extracted without installing it.
`shortcuts` maps a start menu name to a program of `bin`.
Command line tools go in `C:/Toolchain/<name>` in lowercase, and desktop apps in `C:/Program Files/<Name>`, which asks for administrator rights.
`writable` lists the folders of a desktop app that the program writes into, `.` is all of it.
A Windows `download` with `args` is an installer, it runs with those options and administrator rights. `{version}` in `args` and `creates` is the version.
The installer is removed from `dest` once the program is there.
It runs when the `creates` file is missing, or when `version_command` prints an older version than `version`, one of the two is needed.
An installer that ends with an error counts as installed when that check passes, some do it to ask for a restart.

A generated file carries a hash of its content, when it was edited outside the repo the installer asks for `--backup` instead of overwriting it.

A `*` as the source of a link links every visible file of the folder into the destination folder.
A package for the host distribution is used first, then the source.
An app whose block has packages only for other distributions is an error.
Numbers and dates in a file must be quoted, or YAML reads them as something other than text.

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
- `engine/config`: loads and validates the host manifests and the catalog, and keeps the settings of the machine.
- `engine/flow`: builds the plan from the host and the catalog, then applies it.
- `engine/globals`: the errors and the paths every other module uses.
- `engine/input`: reads the command line arguments.
- `engine/output`: turns a plan or a list into text.
- `engine/resources`: one class per kind of resource, each knows how to check and apply itself.
- `engine/system`: what changes between platforms in `platform.py`, the package managers, and the only place that runs commands.
- `main.py`: the entry point, it reads the arguments and runs a command.
- `repo`: the repositories that the catalog apps can ask for.
- `tests`: unit tests in `unit` and their helpers in `helpers`, all on a throwaway repo and home.

## Extending

- New kind of resource: add a class in `engine/resources`, a builder in `engine/flow/phases.py` and its name in `PHASE_BUILDERS`.
- New package manager: add a class in `engine/system/manager.py`, map the distribution in `MANAGERS` and list it in its platform.
- New platform feature: implement it in its class of `engine/system/platform.py` and add the key to `catalog_keys` or `host_features`.
- Tests: run `./run.py test` from the root of the repo, they live in `tests/unit` and their helpers in `tests/helpers`.
