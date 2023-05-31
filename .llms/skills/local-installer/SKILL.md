---
name: local-installer
description: Everything about the declarative installer, its catalog, the host manifests and how to add an app.
---

# Local Installer

- The installer is `source/dotfiles-install/main.py`, it reads a host manifest in `host/<id>/manifest.yml` and the catalog in `source/dotfiles-install/catalog`, compares them with the machine and fixes the difference
- `source/dotfiles-install/readme.md` and `host/readme.md` explain every key, this skill only keeps what they do not say

## General Rules

- An entry has one install method, a `package` for the host distribution wins over `source`, and `source` wins over `download`, so one entry cannot mix a package with a file
  - Example: `gdb-dashboard` needs a package and a file, so the package is its own entry, `dev/pygments`, and `gdb-dashboard` lists it under `requires`
- An app lists its files in `config/app/<name>` and must also be listed in `apps` of the host manifest, a `requires` entry joins the plan by itself and does not need to be listed
- Name an entry after the tool, not after the package, like `fd` for `fd-find` and `delta` for `git-delta`
- Phases always run in this order: repos, developer, prepare, packages, portables, features, sources, downloads, setup, modules, command, links, merges, seeds, fonts, npm, etc, services, machine
  - `developer` goes before `packages` so `winget` can link portable programs, when it still fails `portables` links them
  - `prepare` holds the `setup` with `early: true`, like `sys/onedrive`, what changes where the installers write, when one fails nothing else is applied
  - `npm` runs after `links` on purpose, the `npm` app links `~/.npmrc` that moves the global prefix to `~/.local`, so npm needs no sudo and downloads like the Chrome of `pageres-cli` go to the user and not to root
- Prefer a Fedora package, then a file or binary download, then a source build, and npm only when the tool has no other way
- The installer never removes anything, `unlisted` only shows the packages the host does not declare
  - The only exceptions are `sys/onedrive`, `sys/teams` and `sys/copilot`, the user asked for them to be uninstalled

## Specialized Rules

### A new machine

- The user tries it as a first boot: downloads the ZIP, extracts it and runs the bootstrap, with nothing installed and no `.git`
- No manual step and no `git` command can be asked of the user, what is missing the setup installs itself
  - The only exception is the password of `sys/autologon`, typed in its window, it cannot be in a public repo
- The repo stays in `~/works/iardo/software/gitrepo/dotfiles`, `bootstrap.py` blocks any other folder unless `--skip-path-check`
  - The emulator and the ISO pass that option, keep it when changing how they call the bootstrap
- `bootstrap.win.bat` can be moved while it runs, so after `cd` everything is on one line that `cmd` has already read
  - It takes `%~dp0` before the `cd`, a relative path would resolve wrong after it, and it keeps CRLF line ends
- Updating an existing clone was dropped on purpose, the user brings new code with a new ZIP

### Adding an app

- Everything that installs goes in the block of its platform, `gnu`, `mac` or `win`, only what is true everywhere stays outside
- One tool is one file, to support another platform add its block instead of a new entry
- A binary that is a single file goes in `download`, a binary inside an archive goes in `download` with `extract`, a whole program in an archive goes in `download` with `unpack` and `bin`, and an `.rpm` in the release goes in `package` with a `url`
- The checks of all entries run in parallel, so a check only reads and never depends on another one
- After writing the files run `run.py test` and then `source/dotfiles-install/main.py plan`, a new app must show as `new`
- Check that the Fedora package exists with `dnf5 repoquery --disablerepo='*' --enablerepo=fedora --enablerepo=updates <name>`
- Check what a project publishes with `https://api.github.com/repos/<owner>/<repo>/releases/latest`, it lists the assets, and fetch the final URL with `curl -I` before writing it
- A package that leaves a step to the user, like `rustup-init`, gets a `setup` with the command and the file it creates, it runs once and is skipped when that file exists
- A Python app without a binary uses `source` with `python3 -m venv {prefix}` and `pip install .` in `install`, and a Go project without `go.mod` runs `go mod init` in `build` behind a test, because the checkout is kept and its commands run again
- A `download` with `extract` needs the member name exactly as the archive stores it, list it with `tar -tf` on a downloaded copy, a pipe cannot detect the compression, and `dest` can rename the file
- Pin the version in `download.version`, a file that exists is never downloaded again, so an upgrade means changing the version and removing the file
- Simulate the install with `dnf5 install --assumeno <names>` to see the size, a package can recommend a huge one
  - Example: `godot` recommends `blender`, which is about 5 GiB, so `godot` uses `weak_deps: false` and `blender` is its own entry
- When the new entry is the first of its kind, add one case of it to `docs/samples/@test-fedora`, see `local-virtual-machine`

### Failures and prompts

- A failed package or phase is reported at the end and the rest goes on
- An installed app must not be left open, a `package` uses `close` or `override` for that
- Downloads come from third parties and can break any day, `winget` retries older versions and a `package` can name a `fallback`
  - A `fallback` needs the signer of the installer, never skip the hash check of `winget`
- Windows asks for administrator rights once, a `setup` that needs them uses `admin: true`, never its own `Start-Process -Verb RunAs`
- Windows is never activated by the installer, it only opens the activation page

### Files with the user or the folder

- A linked file is the same on every machine, so it asks at run time, like `$HOME` or the `repo` of `~/.config/dotfiles/config.ini`
- A file of `merges`, `seeds` or `etc` can use `@HOME@`, `@REPO@` and `@USER@`, the installer writes the values

### Windows

- A config that one system needs different uses `merges`, the shared file plus `<name>.gnu.json` and `<name>.win.json`, a key cannot be in both
  - Example: `vscode`, what is changed from its interface stays in the generated file, copy it to the source and apply with `--backup`
- A file that differs per system has the system before its extension, in the folder of its app, `gnu`, `mac` or `win`
  - Example: `config/app/alacritty/alacritty.win.toml`, a file without an extension ends in it, like `.vimrc.win`
- An app that only one system has keeps its plain name, and its files still carry the system
  - Example: `config/app/glazewm/config.win.yaml`
- A desktop program goes in `C:/Program Files/<Name>/{version}`, a command line or development tool in `C:/Toolchain/<name>/{version}`, in lowercase
- A program that writes inside its own folder lists it in `writable`
- A registry change is a `.reg` file in `static/registers`
- Test a new entry with `plan --app <app>` and `apply --app <app>`, so nothing else is installed

### Host manifests

- A file that differs per host goes in `host/<id>`, without the host in its name, and the manifest of that host names it in `src`
  - Example: `host/iardo-elitedesk/etc/vconsole.conf`
- A linked file is a symlink to the repo, so editing it in the repo changes the machine at once
  - Example: `git` got `pager = delta` before `delta` was installed and `git diff` failed until the packages were applied
- Lists in a host manifest are kept in alphabetical order
