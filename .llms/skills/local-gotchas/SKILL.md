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

- SSH clones a private repository but cannot list it, `github-clone.py` needs `gh auth login` to know it exists
- The GitHub API allows 60 requests an hour without a token, `https://api.github.com/rate_limit` shows what is left, so batch the release checks
- The tool shell is zsh, an unquoted `$var` is not split into words and a glob with no match is an error, run multi-word expansions inside `bash -c`
- `pgrep -f <name>` matches the shell that runs it, so a wait loop built on it never ends
- The user publishes with `commit --amend`, so a `git pull --ff-only` in any clone fails after it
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

- From the Claude Code shell the Mac answers with `SSH_AUTH_SOCK=$XDG_RUNTIME_DIR/gcr/ssh ssh macmini.iardo.home`
  - That shell is not a login one on the Mac, so call programs of Homebrew by their full path, like `/opt/homebrew/bin/docker`
- `AddKeysToAgent yes` does nothing when no agent is running, so every connection asks for the passphrase, the `ssh-agent` app enables the user unit `gcr-ssh-agent.socket`, which keeps the passphrase in the login keyring, and `zsh-dev.zsh` exports `SSH_AUTH_SOCK` as `$XDG_RUNTIME_DIR/gcr/ssh`
- A tool that connects by IP and not by name, like `xxh`, does not match a `Host` block of `~/.ssh/config`, so the key of that block is not offered

### Windows

- `nvim` does not find the `pwsh` of the Store, `executable('pwsh')` is `0`, so `Mason` uses Windows PowerShell 5.1
- A config can work only because of what the machine already had, so try a new app with empty folders
  - Example: `nvim` compiled its parsers with a Visual Studio that was already installed, run it with `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME` and `XDG_CACHE_HOME` on new folders
- OneDrive moves Documents on a new Windows, PowerShell then reads its profile and modules from there, `sys/onedrive` uninstalls it
- A DLL of an Explorer shell extension stays locked until `explorer.exe` restarts
- A `winget` package can fail with `Installer hash does not match` when its publisher replaces the file
  - Example: `WeMod` became `Wand` and the only version in `winget` stayed old, it has a `fallback`
- A download with the default agent of Python can get `403`, like `api.wemod.com`, the installer sends `dotfiles-installer`
- A download that changes its `dest` leaves the old folder and its `PATH` entry, which still wins over the new one, remove both by hand
- A folder that cannot be renamed is open somewhere, `handle.exe` of Sysinternals run as administrator names the process
  - Example: a VS Code helper held `C:\Program Files\mpv` and opened it again, stop it and rename in the same script
- A font patched with wrong glyph flags makes Alacritty close with a panic, `scripts/font/patch.py` cleans them
- Chrome does not let a tool drive the everyday profile, open a separate one with `Playwright`, the user logs in once, and delete it after
- A program started from a Claude Code shell inherits `NO_COLOR=1` and `GIT_EDITOR=true`, so its consoles have no color and `git commit --amend` opens no editor, start it with `env -u NO_COLOR -u GIT_EDITOR`
- Batch variable names ignore case, so `source_skills` and `SOURCE_SKILLS` are one variable, and the second `set` wins
- A `Win+Shift+R` sent by a script does not reach the hotkey of `komorebi.win.ahk`, Windows starts its screen recording, restart `komorebi` with `komorebic stop` and `start`
- A program copied by hand counts as installed, so the catalog never replaces it
  - Example: a portable `TeraCopy` in `C:\Program Files` crashed, its `Portable` file made it save data in a folder it cannot write
- A program folder that already exists is taken as installed, so it gets no copy and no `writable` permission
  - Example: an old `C:\Program Files\Sunshine\<version>` without its `config` folder
- `Flameshot` 12.1 does not save the tool size set with its slider, only the one set with the mouse wheel or the keyboard
- `flameshot.exe gui` exits without opening anything, `komorebi.win.ahk` presses Print Screen instead
  - Print Screen belongs to Snipping Tool until `PrintScreenKeyForSnippingEnabled` is `0`
- `komorebic start` may never return, run it without waiting and poll `komorebic state`
- Git cannot create paths over 260 characters and some `nvim` plugins have them, `core.longpaths` in `.gitconfig` allows it
- `nvim` closed while it installs parsers leaves lock files in `%LOCALAPPDATA%\tree-sitter\lock` that make those parsers fail, delete them
- Never simulate the `Esc` key to test a hotkey, it interrupts the Claude Code chat, close the test window with `WM_CLOSE`
- A background script that waits on a browser keeps running after its window is closed, stop its task too
- A bar widget that rebuilds its elements loses clicks, replace them only when they change
- `Zebar` only removes a tray icon when its app asks, sending it an event fails once the app is gone, `checkTray` of `bar.js` uses that
  - `Safely Remove Hardware` loses its tooltip when it is sent one, so it is not asked
- `Zebar` is started with its `startup` argument, as `komorebi.win.ahk` does, without it the tray can miss icons
- A change to `bar.js` loads only when `Zebar` restarts, `Win+Shift+R` does it
- A program started from a Claude Code shell also gets its old `PATH`, start it through `explorer.exe` for a clean one
- `winget` cannot uninstall a user scope package with administrator rights
- Windows reads the pins of the start menu at the next sign in, `Export-StartLayout` gives the ids of the current ones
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
- A scheduled task of `SYSTEM` is invisible without administrator rights, so its `creates` stays `new` until `icacls` grants users read, as `sys/boot-order` does
- In PowerShell `-notmatch` on an empty pipeline result is not true, so an `if` that should exit goes on, cast the value with `[string]`
- A hotkey of a program without administrator rights does not see the keys while an elevated window has the focus, so `Win+Shift+S` can open Snipping Tool instead of `Flameshot`
- With the `layered_applications` rule of every `.exe`, `komorebi` can tile the `Default IME` window of a program, it shows nothing and takes the clicks, the class `IME` is ignored
- A COM call inside `#HotIf` of AutoHotkey fails, so `VirtualDesktopAccessor` answers `-1` there and every key passes to Windows, keep the value in a variable a timer updates
- A full screen game that changes the resolution makes Windows lose the space `Zebar` reserves, maximized windows cover it, `komorebi.win.ahk` starts it again
- The drawing layer of `MarkerOn` is a window, with the `layered_applications` rule `komorebi` tiles it, so `markeron.exe` is ignored
- A restart of `komorebi` takes back the windows it had, from `komorebi.state.json`, so a new ignore rule only reaches a window opened after it
- The folder dialog of `GOG Galaxy` shows no folders while `komorebi` manages it, floating it is not enough, every dialog is ignored, and a `manage` rule of `applications.json` wins over that, `windows-komorebi.py` drops it
- Reloading `komorebi.win.ahk` or restarting `komorebi` can stack the windows the user has open, warn them and wait before doing it
- Tabularis skips a plugin folder that is a junction, copy it, and check that the app lists the plugin before saying it is installed
- The `.llms` setup runs `linkdirs.bat` by its path, by hand from the tool shell it is `cmd //c '.\linkdirs.bat'`, without `.\` it is not found
