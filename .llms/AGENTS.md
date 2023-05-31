# Dotfiles

Personal dotfiles and the tools that set up a Fedora machine from them, with i3, zsh, Alacritty and Neovim.
The repo is public.

## Environment file

The file `.llms/env.md` stores global variables the project uses internally.
They are not necessarily defined anywhere else, like a shell or a `.env` file.
Skills read them to get context about the project, so keep the file up to date.

## Reference skills

These hold the project's own rules and data.
They are not loaded up front, read the one that covers the area a task touches, before starting on it.

| Skill                                         | What it covers                                                       |
| --------------------------------------------- | -------------------------------------------------------------------- |
| `.llms/skills/local-gotchas/SKILL.md`         | What already cost time here: commands, display and package traps     |
| `.llms/skills/local-installer/SKILL.md`       | The installer, the catalog, the host manifests and how to add an app |
| `.llms/skills/local-virtual-machine/SKILL.md` | How the emulator, the installer ISO and the golden image work        |

## Layout

| Path           | What it holds                                                                                  |
| -------------- | ---------------------------------------------------------------------------------------------- |
| `.cache/`      | Downloads, ISOs, virtual machine images and runs, ignored by git                               |
| `changelog.md` | What changed in each version, `release` reads it                                               |
| `config/`      | The files the apps link or copy, `config/app/<name>` per app and `config/etc` for system files |
| `docs/`        | Notes like troubleshooting                                                                     |
| `host/`        | One folder per machine, with its `manifest.yml`                                                |
| `licenses/`    | Licenses of the third party files the repo ships                                               |
| `scripts/`     | Standalone scripts that run by themselves, on any system, all of them on the `PATH`            |
| `source/`      | The tools, one folder each, `emulator`, `image`, `install`, `release` and `sync`               |
| `static/`      | Fonts and other assets the installer copies                                                    |
| `version`      | The current version, as `MAJOR.MINOR.PATCH`                                                    |

## Commands

| Command                   | What it does                                                                         |
| ------------------------- | ------------------------------------------------------------------------------------ |
| `source/emulator/main.py` | `test` tries the lean host in a virtual machine, `iso` and `golden` try the real one |
| `source/image/main.py`    | `build` makes the installer ISO in `.cache/image`                                    |
| `source/install/main.py`  | `plan` shows what differs from the host and `apply` fixes it                         |
| `source/release/main.py`  | `bump` raises the version and `draft` creates the draft release                      |
| `source/sync/main.py`     | `specs` and `bruno` profiles, `plan` shows the missing links, `apply` creates them   |
| `tests.py`                | Every project has one, run it before saying a change is done                         |

## Rules

### General Rules

- Every tool is Python, with no make and no shell wrappers.
- Everything is explicit, with no hidden defaults or magic.
- Never commit secrets, the repo is public, SSH keys are placed by hand.
- Only the user runs git commands that write, never commit, push, tag, reset or revert, only edit the working tree.
- Write docs in English, `readme.es.md` is the Spanish copy of the root readme.

### Specific Rules

#### Catalog

- Apps are added in batches, by how hard they are to install.
- Each app is one file in `source/install/catalog/<category>`, with the categories `app`, `hw`, `sys` and `dev`.
- Its files live in `config/app/<name>`, and the app must also be listed in the host manifest.
- Prefer a Fedora package, then a file or binary download, then a source build, and npm only when there is no other way.

#### Emulator

- `@test-fedora` stays lean, with one case of each kind of entry and nothing more.
- The ISO and the golden image apply the real host `iardo-desktop-game-gnu`, with everything.

#### Image

- `iardo-desktop-game-gnu-unattended.iso` has the user `admin` with the password `admin` and wipes the first disk, so it is only for the virtual machine and is never published.

#### Release

- A release is a tag `v<version>` that the user creates and pushes, `source/release/main.py draft` only makes the draft after that.
- The version lives in `version` and the notes in `changelog.md`.
