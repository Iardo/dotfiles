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
