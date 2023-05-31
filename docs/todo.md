# ToDo

Small tasks that do not need a spec or a plan, `tasks.py` lists them with those.
Each title starts with the module or app it is about, and its `NoteId` links to a heading in `Notes`.

| NoteId | Task                                           | Status | Date       |
|--------|------------------------------------------------|--------|------------|
| 0005   | `repos-check`: try the zsh part on Linux       | todo   | 2027-01-01 |
| 0004   | `install`: clean install test with Pegasus     | todo   | 2027-01-01 |
| 0003   | `komorebi`: Pegasus and its games on desktop 2 | done   | 2026-12-31 |
| 0002   | `discord`: save the user settings              | done   | 2026-12-29 |
| 0001   | `onedrive`: try it on a new Windows            | done   | 2026-12-29 |

## Notes
### 0005 - `repos-check`
It was only tried on Windows, which has no zsh. Check the tree, that `--update` asks before every `reset --hard`,
and the warning on entering a repo, see `config/app/zsh/zsh-repos.zsh`.

---
### 0004 - `install`
Clean install in the Windows emulator, with `cfg-pegasusfe` cloned.
Pegasus ends up installed, copied to `cfg-pegasusfe` with its shortcuts, and pinned in Start.

---
### 0003 - `komorebi`
Pegasus, and the games and emulators it launches, open on the second virtual desktop.
Pegasus runs from its copy in `cfg-pegasusfe`, the rules are in `config/app/komorebi/komorebi.win.json`.

---
### 0002 - `discord`
Its settings are in the repo, so it opens minimized and does not start with Windows.

---
### 0001 - `onedrive`
`sys/onedrive` uninstalls it before anything else is installed, so nothing is written inside its folders.
