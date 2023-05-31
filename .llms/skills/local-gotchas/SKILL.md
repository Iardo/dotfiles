---
name: local-gotchas
description: Everything that already cost time in this repo, so it is not found again.
---

# Local Gotchas

- Each item is something that looked right and was not, check here before spending time on the same area

## General Rules

- A fix that cannot be tried here, like the early NVIDIA load or a real USB install, must be reported as not tested, never as done

## Specialized Rules

### Commands

- The GitHub API allows 60 requests an hour without a token, `https://api.github.com/rate_limit` shows what is left, so batch the release checks
- The tool shell is zsh, an unquoted `$var` is not split into words and a glob with no match is an error, run multi-word expansions inside `bash -c`
- `pgrep -f <name>` matches the shell that runs it, so a wait loop built on it never ends
- `/usr/sbin` is a symlink to `/usr/bin`, so two paths for the same program differ as text, compare them with `os.path.realpath`

### Display

- `fbcon` can reset `cursor_blink` when it takes the console over, so a systemd unit waits 3 seconds and then writes `0`, a tmpfiles rule did not work
- fontconfig falls back to `DejaVu Sans` before `Symbols Nerd Font` for a missing icon, which draws a hatched box, `config/app/fontconfig/fonts.conf` appends the Nerd font to fix it
- GTK3 ignores `gtk-icon-sizes`, Thunar sets its toolbar size in code, and nothing but `GDK_SCALE` or another program changes it
- Thunar only gets its wanted double size when systemd runs it, `config/app/thunar/scale.conf` sets the scale and restarts it, and the i3 config starts it
- GTK3 never draws a row shorter than `expander-size` plus half the `horizontal-separator`, so a big horizontal one hides the vertical one

### Packages

- A name that two programs share is a trap, `~/.local/bin` comes before `/usr/bin` in the `PATH`, so a new `mcat` would hide the `mcat` of `mtools`
- `dnf5 repoquery` asks to import the key of repos like `ddev` and stops, restrict it with `--disablerepo='*' --enablerepo=fedora --enablerepo=updates`
  - With a long list of names it printed nothing, dump every name with `--qf '%{name}\n'` and `grep` it instead
- `dnf swap ffmpeg-free ffmpeg --allowerasing` is needed once on a machine that already has `ffmpeg-free`, a fresh install has none and installs `ffmpeg` directly from RPM Fusion
- balenaEtcher starts its flasher through `pkexec`, and i3 runs no polkit agent by itself, so it failed with `Error starting flasher sidecar process`, the `lxpolkit` app and its `exec` line in the i3 config fix it
- Fedora has no generic `npm` package, `nodejs22-npm` is the real name and changes with the default Node stream

### First boot

- `dotfiles-firstboot.service` runs before `getty@tty1`, so a hook that starts a unit ordered after it waits forever, like `systemctl enable --now fbcon-cursor.service` did, use `--no-block`

### SSH

- `AddKeysToAgent yes` does nothing when no agent is running, so every connection asks for the passphrase, the `ssh-agent` app enables the user unit `gcr-ssh-agent.socket`, which keeps the passphrase in the login keyring, and `zsh-dev.zsh` exports `SSH_AUTH_SOCK` as `$XDG_RUNTIME_DIR/gcr/ssh`
- A tool that connects by IP and not by name, like `xxh`, does not match a `Host` block of `~/.ssh/config`, so the key of that block is not offered

### Windows

- A config can work only because of what the machine already had, so try a new app with empty folders
  - Example: `nvim` compiled its parsers with a Visual Studio that was already installed, run it with `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME` and `XDG_CACHE_HOME` on new folders
- A DLL of an Explorer shell extension stays locked until `explorer.exe` restarts
- A download that changes its `dest` leaves the old folder and its `PATH` entry, which still wins over the new one, remove both by hand
- A folder that cannot be renamed is open somewhere, `handle.exe` of Sysinternals run as administrator names the process
  - Example: a VS Code helper held `C:\Program Files\mpv` and opened it again, stop it and rename in the same script
- A font patched with wrong glyph flags makes Alacritty close with a panic, `scripts/font/patch.py` cleans them
- Chrome does not let a tool drive the everyday profile, open a separate one with `Playwright`, the user logs in once, and delete it after
- A program started from a Claude Code shell inherits `NO_COLOR=1`, so its consoles have no color, start it with `env -u NO_COLOR`
- A program copied by hand counts as installed, so the catalog never replaces it
  - Example: a portable `TeraCopy` in `C:\Program Files` crashed, its `Portable` file made it save data in a folder it cannot write
- A program folder that already exists is taken as installed, so it gets no copy and no `writable` permission
  - Example: an old `C:\Program Files\Sunshine\<version>` without its `config` folder
- `Flameshot` 12.1 does not save the tool size set with its slider, only the one set with the mouse wheel or the keyboard
- `flameshot.exe gui` exits without opening anything, `config/app/flameshot/hotkey.py` presses Print Screen instead
  - Print Screen belongs to Snipping Tool until `PrintScreenKeyForSnippingEnabled` is `0`
- `komorebic start` may never return, run it without waiting and poll `komorebic state`
- Git cannot create paths over 260 characters and some `nvim` plugins have them, `core.longpaths` in `.gitconfig` allows it
- `nvim` closed while it installs parsers leaves lock files in `%LOCALAPPDATA%\tree-sitter\lock` that make those parsers fail, delete them
- Never simulate the `Esc` key to test a hotkey, it interrupts the Claude Code chat, close the test window with `WM_CLOSE`
- A background script that waits on a browser keeps running after its window is closed, stop its task too
- A bar widget that rebuilds its elements loses clicks, replace them only when they change
- A program killed by force leaves its icon in the `Zebar` tray, restart `Zebar` to clear it
- `python -I source/dotfiles-install/main.py` fails with `ModuleNotFoundError`, run it without `-I`
- The Claude Code extension reads `claudeProcessWrapper` and `environmentVariables` only from the user settings, a workspace value is ignored
- To see inside `Zebar`, start it with `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9222` and open `http://127.0.0.1:9222`
- `tree-sitter` looks for the Visual Studio compiler, the `nvim` config sets `CC=gcc`
- `zebar` with a `systray` provider poses as the Windows taskbar, so icons cannot be dragged onto the real one while it runs
- VS Code Settings Sync overwrites the generated `settings.json` with the one of another system, keep `Settings` unchecked in the sync
- Moving the clock back freezes the `tkinter` timers of `dmenu` and `tabbar` until the old time comes again, `Win+Shift+R` restarts both
- winget takes over a second per question and fails with `0x8A150001` when asked several at once, so the installer reads the whole list once and asks one at a time
- `Windows Terminal` does not see an edit of the repo file its `settings.json` links to, make the link again or restart it
- `zellij` opens `cmd` when `SHELL` is not set, the Windows Terminal profile sets it to `pwsh.exe`
