# Changelog

## [Unreleased]

### Features

#### New ones

- `docker`: caps the container logs with the `local` driver, 50 MB in 3 files per container.
- `systemd`: caps the coredumps kept, `MaxUse=1G` and `KeepFree=10G`.
- `autologon`: Windows signs in by itself, the password is typed once per machine.
- `boot-order`: Fedora goes back to the first boot entry each time Windows starts.
- `obs-studio`: opens in the tray at login, `Win+Shift+I` takes a screenshot of the game, saved in `Videos/Captures`, with a bell.
- `copilot` and `teams`: uninstalled and kept out of Windows.
- `repos-check`: lists the repos of `~/works` behind their remote, updates them with `--update`, and warns on entering one.
- `infisical`: new app, its machine identity goes in `~/.config/infisical/claude.env`.
- `dgvoodoo2`: new app, ready for old games, no game uses it yet.
- `discord`: keeps its settings in the repo, opens minimized and does not start with Windows.
- `dmenu`: loaded at login on Windows, so the first `Win+D` does not wait.
- `github-cli`: new app.
- `localsend`: new app, shares files with phones and other computers over the local network, with its alias, theme and no animations kept in the repo.
- `github-repos`: clones the private repositories too, signed in with `gh auth login`.
- `gog-galaxy`: new app, starts with Windows.
- `komorebi`: the other virtual desktops of Windows stay plain, with no bar and no focus by the mouse.
- `komorebi`: two virtual desktops from the start, the games move to the second one, the focus does not follow the mouse while one has it.
- `install`: the `extensions` of an entry install VS Code extensions, `unlisted` shows the ones left over.
- `llms`: links the global files of the LLM agents.
- `komorebi`: the bar starts again when a full screen game makes Windows lose its space.
- `komorebi`: `Win+Shift+S` for Flameshot comes from `komorebi.win.ahk`, its own script is gone.
- `tabularis`: new app on Windows, with the DuckDB plugin to open NDJSON, CSV and Parquet files as tables.
- `tigervnc`: new app, a VNC viewer.
- `pegasus`: runs from `cfg-pegasusfe`, with its configuration, when that repo is cloned.
- `komorebi`: Pegasus and its emulators open on the second virtual desktop, like the games.
- `komorebi`: a minimized game comes back when its virtual desktop is shown again.
- `komorebi`: `Win+F` turns the window of a game into a borderless full screen one, and back.
- `markeron`: thinner strokes, one size under the default in every tool, close to gromit-mpx.
- `lock-screen`: only the wallpaper and the sign in.
- `komorebi`: ignores the drawing layer of MarkerOn, it was tiled in half of the screen.
- `quicklook`: opens at login.
- `window-animations`: Windows does not animate the minimizing and restoring of windows.
- `start-menu`: pins its apps in order and lists all apps.
- `steam` and `epic-games-launcher`: start with Windows.
- `taskbar`: compact, hidden, with its pins and the order of its tray icons.
- `wallpaper`: applied by the setup.
- `zebar`: orders its tray and drops the icons of programs that quit.

## [1.0.0] - 2026-12-15

Personal dotfiles and provisioning for Fedora.


### Features

#### New ones

- `emulator`: tries a host in a throwaway QEMU virtual machine.
- `image`: an ISO that installs Fedora and then applies a host, it asks for the disk, the user and the password.
- `install`: a declarative installer that brings a machine in line with a host manifest.
