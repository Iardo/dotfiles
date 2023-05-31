# Dotfiles

Personal dotfiles and the tools that set up a machine from them, Fedora with i3, zsh, Alacritty and Neovim, and Windows.
The repo is public.

## Environment file

The file `.llms/env.md` stores global variables the project uses internally.
They are not necessarily defined anywhere else, like a shell or a `.env` file.
Skills read them to get context about the project, so keep the file up to date.

## Layout

| Path           | What it holds                                                                                                                   |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `.cache/`      | Downloads, ISOs, virtual machine images and runs, ignored by git                                                                |
| `.github/`     | Images of the readme                                                                                                            |
| `CHANGELOG.md` | What changed in each version, `release` reads it                                                                                |
| `config/`      | The files the apps link or copy, `config/app/<name>` per app and `config/etc` for system files of every host                    |
| `docs/`        | Guides in `docs/guides`, operation steps in `docs/runbooks`, sample hosts in `docs/samples` and pending work in `docs/todo.md`  |
| `host/`        | One folder per machine, with its `manifest.yml` and the files only that machine has                                             |
| `licenses/`    | Licenses of the third party files the repo ships                                                                                |
| `run.py`       | Runs the tasks of the project, without arguments it lists them                                                                  |
| `scripts/`     | Scripts of the project, like `pipeline/test.py`, `run.py` calls them                                                                     |
| `source/`      | The modules, `dotfiles-core`, `dotfiles-emulator`, `dotfiles-image`, `dotfiles-install`, `dotfiles-release` and `dotfiles-sync` |
| `static/`      | Fonts and other assets the installer copies, and in `static/scripts` the personal scripts of the user, all on the `PATH`        |
| `version`      | The current version, as `MAJOR.MINOR.PATCH`                                                                                     |

## Commands

| Command                            | What it does                                                                         |
|------------------------------------|--------------------------------------------------------------------------------------|
| `run.py test`                      | Runs the tests of every module, run it before saying a change is done                |
| `source/dotfiles-release/main.py`  | `bump` raises the version and `draft` creates the draft release                      |
| `source/dotfiles-emulator/main.py` | `test` tries the lean host in a virtual machine, `iso` and `golden` try the real one |
| `source/dotfiles-image/main.py`    | `build` makes the installer ISO in `.cache/image/linux`                              |
| `source/dotfiles-install/main.py`  | `plan` shows what differs from the host and `apply` fixes it                         |
| `source/dotfiles-sync/main.py`     | `specs` and `bruno` profiles, `plan` shows the missing links, `apply` creates them   |

## Rules

### General Rules

- Every tool is Python, with no make and no shell wrappers.
- Modules share code only through `source/dotfiles-core`, a module never imports another one.
- No ad hoc fixes on a machine, every change is reproducible with the automated installation.
- Everything is explicit, with no hidden defaults or magic.
- Never commit secrets, the repo is public, SSH keys are placed by hand.
- Never write a user name or the folder of the repo in a file of `config/`, see `local-installer`.
- Nothing a run has to remember is kept in the repo, it goes in `~/.config/dotfiles/`.
- Only the user runs git commands that write, never commit, push, tag, reset or revert, only edit the working tree.
- Write docs in English, `readme.es.md` is the Spanish copy of the root readme.
- A new or changed command line option is added to the root readme, its Spanish copy and the readme of its module.

### Specific Rules

#### Catalog

- Apps are added in batches, by how hard they are to install.
- Each app is one file in `source/dotfiles-install/catalog/<category>`, with the categories `app`, `hw`, `sys` and `dev`.
- Its files live in `config/app/<name>`, and the app must also be listed in the host manifest.
- Prefer a Fedora package, then a file or binary download, then a source build, and npm only when there is no other way.

#### Consoles

- Every console has a block cursor that does not blink, set it for a new one too.

#### Emulator

- `docs/samples/@test-fedora` stays lean, with one case of each kind of entry and nothing more.
- The ISO and the golden image apply the real host `iardo-desktop-game-gnu`, with everything.

#### Image

- `iardo-desktop-game-gnu-unattended.iso` has the user `admin` with the password `admin` and wipes the first disk, so it is only for the virtual machine and is never published.

#### Release

- A release is a tag `v<version>` that the user creates and pushes, `source/dotfiles-release/main.py draft` only makes the draft after that.
- The version lives in `version` and the notes in `CHANGELOG.md`.
