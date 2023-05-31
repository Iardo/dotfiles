---
title: "Mac mini setup for the host `iardo-macmini`"
status: in-progress
date: 2026-12-23
base:
---

# Mac mini setup for the host `iardo-macmini`

Plan to set up the Mac mini, the host `iardo-macmini`, an Apple Silicon server managed by Komodo, and the single record of the machine.
Docker runs inside Colima, a Linux virtual machine, and Periphery runs natively as a macOS service.
Every package, command, fix and setting goes here, so it can feed the automation of the setup.

## Context

- Chip: Apple Silicon, arm64.
- Memory: 16 GB, check it with `sysctl hw.memsize`.
- Disk: 228 GiB, 162 GiB free after the cleanup.
- Hostname: `macmini.iardo.home`.
- System: macOS Sonoma 14, with Xcode 15.4 already installed.
- User: `iardo`, the same user runs Colima and Periphery.
- Done by hand on the real machine: SSH, the Homebrew packages, Colima, Periphery and the external disk.
- Done in the repo: `host/iardo-macmini` and the Homebrew support of the installer, tested in a clean Tart machine.
- Not done: the first `apply` of the installer on the real machine.

## Phases

| # | Phase                          | Status      |
|---|--------------------------------|-------------|
| 1 | Remote access                  | done        |
| 2 | Installer and packages         | in-progress |
| 3 | Docker in Colima               | done        |
| 4 | Periphery and the Komodo stack | in-progress |
| 5 | Server tuning                  | in-progress |
| 6 | External disk                  | done        |
| 7 | LLM stack                      | in-progress |
| 8 | Test machine                   | done        |

## Rules

- Declare each tool as a `mac` block of its catalog file, or a new file when it has none.
- Add it to the manifest in alphabetical order.
- Try a change in the Tart machine before the real one.
- `run.py test` passes before closing a phase.

## Phase 1, remote access

### SSH server

- Remote Login was already on, OpenSSH 9.4p1 with LibreSSL 3.3.6 listens on port 22 through `launchd`, on IPv4 and IPv6.

```bash
sudo systemsetup -getremotelogin
sudo systemsetup -setremotelogin on
sudo lsof -iTCP:22 -sTCP:LISTEN
ssh -V
```

- `getremotelogin` must answer `Remote Login: On`.
- `systemsetup` can be refused over SSH until the terminal app gets Full Disk Access in Privacy and Security.

### Terminal over SSH

- The Mac has no terminfo for `alacritty`, so `clear` fails and backspace leaves spaces.
- The fix is to send a known terminal type, in `~/.ssh/config` of the machine that connects:

```
Host macmini.iardo.home
    HostName macmini.iardo.home
    User iardo
    SetEnv TERM=xterm-256color
```

- It only applies when connecting with that exact name, add the short name to the `Host` line to cover both.
- `echo $TERM` inside the session must show `xterm-256color`.
- `clear` on macOS does not erase the scrollback, this alias in the `~/.zshrc` of the Mac does:

```bash
alias clear='clear && printf "\e[3J"'
```

Done when `ssh macmini.iardo.home` logs in after a restart.

## Phase 2, installer and packages

### Installer

- `host/iardo-macmini/manifest.yml` declares the Homebrew packages, the Compose plugin link, Periphery, Tart and both daemons.
  - The LLM stack, the server tuning and SSH are still manual.
- The daemon of Colima passes `--cpu 2 --memory 4 --disk 60`, so a new machine gets the same resources.
- The installer keeps Periphery in `~/.local/bin/periphery`, this machine still has it in `/usr/local/bin/periphery`.
  - Its first `apply` here replaces both plists and reloads the daemons, which restarts Colima and the containers.

- Periphery links against `openssl@3` of Homebrew, without it the daemon never starts.
- Tested on 2026-12-24 in a clean Tart machine, everything applies and Periphery listens on `9120`.
  - Colima cannot start there, the M1 has no nested virtualization.
  - Homebrew compiles many packages on macOS 14, a new machine takes a long while.

See `source/dotfiles-install/readme.md` for the commands.

### Packages

All of them come from Homebrew, apart from Periphery.

| Package          | Why                                                                |
| ---------------- | ------------------------------------------------------------------ |
| `bash`           | Version 5, the scripts of `utils/task/` need associative arrays    |
| `colima`         | Linux virtual machine for Docker, it also installs `lima`          |
| `docker`         | Docker CLI                                                         |
| `docker-compose` | Compose, linked as a Docker plugin, see Docker                     |
| `mole`           | Cleanup and disk analysis, the command is `mo`                     |

```bash
brew install bash colima docker docker-compose mole
```

- Homebrew warned that macOS 14 and Xcode 15.4 are Tier 3, the three Docker packages installed correctly anyway.
- `nvim` is the editor used for every root file, `sudo nvim` edits the plist.
- Periphery is not a package, it is a binary downloaded from the Komodo release, see Periphery.
- Keep Colima, Lima and the Docker CLI updated only with versions that support Sonoma.

Done when `plan` on the real machine reports everything as `ok`.

## Phase 3, Docker in Colima

### Colima

- Colima runs Docker in a Linux arm64 virtual machine, so every image must have an `arm64` build.
- It uses the macOS Virtualization.Framework with `virtiofs` mounts, the guest is Ubuntu 24.04 on aarch64.
- It starts with its own LaunchDaemon, so it starts at boot without anyone logged in, see Start at boot.
  - Do not use `brew services`, it is a LaunchAgent and only starts after `iardo` logs in.
- Its Docker socket is `/Users/iardo/.colima/default/docker.sock`, there is no `/var/run/docker.sock` on this machine.
- The resources are kept in `~/.colima/default/colima.yaml`, so the automatic start already uses them.
- The default was 2 CPUs and 1.9 GiB of memory, it now runs with 2 CPUs, 4 GiB and a 60 GiB disk.
- The disk size can grow but never shrink, Colima prints a warning and ignores a smaller value.
- Containers see the virtual machine, not the Mac, so `beszel-agent` reports the virtual machine.
  - The stats of the Mac itself are in the Servers panel of Komodo.

#### Start at boot

Remove the `brew services` agent, then check that Colima starts from an SSH session with nobody logged in:

```bash
brew services stop colima
rm -f ~/Library/LaunchAgents/sh.brew.colima.plist
colima start
docker ps
colima stop
```

Create the daemon:

```bash
sudo vim /Library/LaunchDaemons/dev.colima.plist
```

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>dev.colima</string>
  <key>UserName</key>
  <string>iardo</string>
  <key>ProgramArguments</key>
  <array>
    <string>/opt/homebrew/bin/colima</string>
    <string>start</string>
    <string>--foreground</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>HOME</key>
    <string>/Users/iardo</string>
    <key>PATH</key>
    <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
  </dict>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <dict>
    <key>SuccessfulExit</key>
    <false/>
  </dict>
  <key>StandardOutPath</key>
  <string>/tmp/colima.log</string>
  <key>StandardErrorPath</key>
  <string>/tmp/colima.log</string>
</dict>
</plist>
```

Set the owner, load it, and check:

```bash
sudo chown root:wheel /Library/LaunchDaemons/dev.colima.plist
sudo chmod 644 /Library/LaunchDaemons/dev.colima.plist
plutil -lint /Library/LaunchDaemons/dev.colima.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/dev.colima.plist
tail -f /tmp/colima.log
```

- The log shows `done` when Docker is ready, then `keeping Colima in the foreground`.
- Run `tail` a few seconds after `bootstrap`, the log does not exist right away.
- Verified on 2026-12-23, after a restart without a login Periphery, Colima and the containers came back alone.

#### Resources

Set the resources, measure, and adjust:

```bash
colima stop
colima start --cpu 2 --memory 4 --disk 60
docker stats --no-stream
colima ssh -- free -m
```

- A free memory under 500 MB, or any swap use, means the memory should go up, for example `--cpu 4 --memory 8`.
- The compose files set no limits, so the real use is the only way to size it.

Daily commands:

```bash
colima status
colima start
colima stop
colima restart
tail -n 20 /tmp/colima.log
```

### Docker

- There is no Docker Desktop, only the Docker CLI and Compose talking to Colima.
- The active context is `colima`, the `default` context points to a socket that does not exist.
- Versions seen: Docker client 29.10.2, server 29.5.2, Compose 5.8.1.
- The server is Ubuntu 24.04.4 LTS, kernel 6.8, `aarch64`, storage driver `overlayfs`, runtime `containerd` and `runc`.

Link Compose as a Docker plugin, so `docker compose` works:

```bash
mkdir -p ~/.docker/cli-plugins
ln -sfn "$(brew --prefix)/opt/docker-compose/bin/docker-compose" ~/.docker/cli-plugins/docker-compose
```

Check it:

```bash
docker context ls
docker version
docker compose version
docker run --rm hello-world
```

Daily commands:

```bash
docker ps
docker ps -a
docker images
docker info
docker system df
```

Careful cleanup, one thing at a time:

```bash
docker container prune
docker image prune
```

- Never run `docker system prune -a --volumes`, it can delete volumes that hold real data.
- Keep backups of the volumes that matter.

Done when Colima and the containers come back after a restart without a login.

## Phase 4, Periphery and the Komodo stack

- Enable the Server in `komodo-srv.toml`, run the Resource Sync, then Deploy the Stack.

### Periphery

- Komodo publishes a native arm64 binary called `periphery-apple`, the official `setup-periphery.py` script needs systemd and cannot be used.
- It runs as a LaunchDaemon, so it starts at boot without anyone logged in.
- It runs as `iardo`, not as root, so it can reach the Colima socket and `~/.docker`.
- It needs no config file in inbound mode, everything is set with environment variables in the plist.
  - Never set `PERIPHERY_CORE_ADDRESS` or `PERIPHERY_CONNECT_AS`, they switch it to outbound.
- No public key was shown for approval in the Komodo UI, the connection was accepted without it.
- The version must match the Core image, currently `2.3.2`.

The environment variables of the plist:

| Variable                   | Value                                                | Why                                              |
| -------------------------- | ---------------------------------------------------- | ------------------------------------------------ |
| `DOCKER_HOST`              | `unix:///Users/iardo/.colima/default/docker.sock`    | Periphery reads container state from this socket |
| `HOME`                     | `/Users/iardo`                                       | A daemon does not get it by itself               |
| `PATH`                     | `/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:...` | Homebrew `bash` and `docker` come first          |
| `PERIPHERY_PORT`           | `9120`                                               | The default is `8120`, this repo uses `9120`     |
| `PERIPHERY_ROOT_DIRECTORY` | `/Users/iardo/.komodo`                               | The default `/etc/komodo` is not writable        |

#### Install

Download the binary, check the version, and move it into place:

```bash
curl -fsSL -o /tmp/periphery https://github.com/moghtech/komodo/releases/download/v2.3.2/periphery-apple
chmod +x /tmp/periphery
xattr -d com.apple.quarantine /tmp/periphery 2>/dev/null
sudo mkdir -p /usr/local/bin
sudo mv /tmp/periphery /usr/local/bin/periphery
periphery --version
```

Create the daemon:

```bash
sudo nvim /Library/LaunchDaemons/dev.komodo.periphery.plist
```

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>dev.komodo.periphery</string>
  <key>UserName</key>
  <string>iardo</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/local/bin/periphery</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>HOME</key>
    <string>/Users/iardo</string>
    <key>DOCKER_HOST</key>
    <string>unix:///Users/iardo/.colima/default/docker.sock</string>
    <key>PERIPHERY_PORT</key>
    <string>9120</string>
    <key>PERIPHERY_ROOT_DIRECTORY</key>
    <string>/Users/iardo/.komodo</string>
    <key>PATH</key>
    <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
  </dict>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>/tmp/periphery.log</string>
  <key>StandardErrorPath</key>
  <string>/tmp/periphery.log</string>
</dict>
</plist>
```

Set the owner, load it, and check:

```bash
sudo chown root:wheel /Library/LaunchDaemons/dev.komodo.periphery.plist
sudo chmod 644 /Library/LaunchDaemons/dev.komodo.periphery.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/dev.komodo.periphery.plist
sudo launchctl print system/dev.komodo.periphery | grep -E 'state|pid'
tail -n 5 /tmp/periphery.log
sudo lsof -iTCP -sTCP:LISTEN -nP | grep periphery
```

The log must show `Server starting on https://[::]:9120` and no warning about the Docker socket.

#### Restart after a change

```bash
sudo launchctl bootout system/dev.komodo.periphery
sleep 3
sudo launchctl bootstrap system /Library/LaunchDaemons/dev.komodo.periphery.plist
```

`sudo launchctl kickstart -k system/dev.komodo.periphery` restarts it without reloading the plist.

### Repo changes

- `host/iardo-macmini/komodo-override.yml` is merged over `komodo-dpl.yml` by the Stack, see `file_paths` in `komodo-stk.toml`.
  - It pins `caddy-ui-backend` and `caddy-ui-frontend` to 3.12.2, because 3.9.1 has no arm64 build.
  - It sets `devices: !reset []` on `beszel-agent`, because `/dev/sda` does not exist in the virtual machine.
  - A generic variant of `serv/caddy` was rejected, the change would have hit every host.
- `host/iardo-macmini/komodo-srv.toml` is `enabled = true` with `address = "https://macmini.iardo.home:9120"`.
- `host/iardo-macmini/komodo-stk.toml` has `clone_path` and `run_directory` at `/Users/iardo/Server/srv-kube`.
  - `/etc` belongs to root on macOS and Periphery runs as `iardo`.
  - It has `ignore_services = ["dozzle-init"]`, and `file_paths` points to `komodo-dpl.yml` and the override.
  - Its `pre_deploy` also runs `serv/openhands/task/task-set-agent.sh`, see OpenHands.
- `utils/task/task-container-restart-if-changed.sh` computes the hash with `sha256sum` or, if missing, `shasum -a 256`.
- A change in `komodo-stk.toml` or the override only applies after a Resource Sync, then a Deploy.

Done when the Server and the Stack show as running in Komodo.

## Phase 5, server tuning

### Server tuning

- The HDMI cable saves under 1 W when removed, an idle Apple Silicon Mac mini uses 4 to 7 W.
  - A dummy HDMI plug helps if Screen Sharing is used without a monitor.
- The window server cannot be turned off on macOS.
- Wi-Fi and Bluetooth were turned off from the settings app.

Sleep, wake, and restart after a power cut:

```bash
sudo pmset -a sleep 0 disksleep 0 displaysleep 5 womp 1 autorestart 1 powernap 0
pmset -g
```

Stop automatic macOS updates, which restart the machine without warning:

```bash
sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate AutomaticDownload -bool false
sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate AutomaticallyInstallMacOSUpdates -bool false
sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate ConfigDataInstall -bool false
sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate CriticalUpdateInstall -bool false
```

Boot without waiting for a password:

```bash
fdesetup status
sudo fdesetup disable
```

- With FileVault on, a restart waits for the password on screen and the server stays offline.
- The automatic login is not needed, SSH, Periphery and Colima all start while the login screen is showing.

Screen Sharing:

```bash
sudo /System/Library/CoreServices/RemoteManagement/ARDAgent.app/Contents/Resources/kickstart \
  -activate -configure -access -on -privs -all -restart -agent
```

Lighter system:

```bash
sudo mdutil -a -i off
sudo tmutil disable
defaults write com.apple.assistant.support "Assistant Enabled" -bool false
defaults write com.apple.Siri StatusMenuVisible -bool false
launchctl disable gui/$(id -u)/com.apple.photoanalysisd
launchctl disable gui/$(id -u)/com.apple.mediaanalysisd
defaults write com.apple.CrashReporter DialogType none
```

Done when every command of the phase is applied and reads back the expected value.

## Phase 6, external disk

### External disk

- A SanDisk SSD Plus of 120 GB over a USB adapter, formatted as APFS with the name `luna`, mounted on `/Volumes/luna`.
- It was formatted on 2026-12-23, the disk number can change, check it before any command that writes.

```bash
diskutil list external physical
diskutil eraseDisk APFS luna GPT disk6
```

- `eraseDisk` deletes the whole disk.

Done when `diskutil list` shows `luna` and it is mounted on `/Volumes/luna`.

## Phase 7, LLM stack

### LLM stack

- Open WebUI, ZeroClaw and OpenHands run in Colima, they only call a model server, they do not run models.
- The model server runs natively on the Mac, because Metal is not available inside the Colima virtual machine.
- `llama-swap` listens on `0.0.0.0:8080` and starts `llama-server` for the model a request names, stopping the previous one.
  - Only one chat model sits in memory at a time, the machine has 16 GB shared by CPU and GPU.
  - Models idle for 30 minutes (`ttl: 1800`) are unloaded, which also frees memory for ComfyUI.
  - The embeddings model is the exception, it stays loaded next to the chat model, see Embeddings.
- Containers reach it through `host.docker.internal:8080`, the panel is at `http://macmini.iardo.home:8080/ui/`.
- Open WebUI: `OPENAI_API_BASE_URL` in `serv/openwebui/.env`, already pointing there.
  - `OPENWEBUI_DEFAULT_MODELS` in `host/iardo-macmini/.env` sets the model new chats start with, now `qwen3.5-9b`.
- ZeroClaw: a `custom` provider from `ZEROCLAW_LLM_URI` and `ZEROCLAW_LLM_MODEL` in `host/iardo-macmini/.env`.
  - The compose file sets `custom.default` as the agent provider and a request timeout of 600 s (`ZEROCLAW_REQUEST_TIMEOUT`), the default of 30 s cut every answer of the 9B.
  - Test without the dashboard: pair with the code, then `curl -X POST http://localhost:30000/webhook -H "Authorization: Bearer <token>" -d '{"message":"hola"}'`.
  - Pairing code for a new browser: `docker exec zeroclaw-web zeroclaw gateway get-paircode --new`.
- OpenHands and OpenCode are the agents, see their own sections.

#### Agent

- It must be a LaunchAgent, not a LaunchDaemon: Metal cannot create a command queue outside a logged-in graphical session.
  - As a daemon `llama-server` fails with `ggml_metal_init: error: failed to create command queue`, llama-swap then answers `upstream command exited prematurely`.
  - `stat -f "%Su" /dev/console` prints `root` when nobody is logged in at the screen, it must print `iardo`.
- It needs the user logged in at the console, the machine has automatic login for `iardo` (FileVault is off), so it logs in by itself after a boot.
- The plist is versioned in `host/iardo-macmini/data/llamacpp/llama-swap.plist`, it has no `UserName`, an agent runs as the user who logs in.

```bash
sudo cp /Users/iardo/Server/srv-kube/host/iardo-macmini/data/llamacpp/llama-swap.plist /Library/LaunchAgents/dev.llamaswap.plist
sudo chown root:wheel /Library/LaunchAgents/dev.llamaswap.plist
sudo chmod 644 /Library/LaunchAgents/dev.llamaswap.plist
launchctl bootstrap gui/$(id -u) /Library/LaunchAgents/dev.llamaswap.plist
```

Check it and test a model:

```bash
tail -n 5 /tmp/llama-swap.log
curl -s http://localhost:8080/v1/models
curl -s http://localhost:8080/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"qwen3.5-9b","messages":[{"role":"user","content":"hola"}]}'
```

After editing `llama-swap.yml`, restart with `launchctl kickstart -k gui/$(id -u)/dev.llamaswap`.
The plist points at the Stack clone, so run it after the first Deploy has cloned the repo.

#### Automatic login

- `sysadminctl -autologin set` fails here with `SACSetAutoLoginPassword error:22`, so `/etc/kcpassword` is written by hand.
- The file is the password XORed with a fixed key, owner `root:wheel`, mode `600`, and `autoLoginUser` must be set.
- Check it after a reboot with `stat -f "%Su" /dev/console`, it must print `iardo`.

#### Embeddings

- `bge-m3` (1024 dimensions) is served by llama-swap at `/v1/embeddings`, chosen because it beat Qwen3-Embedding-0.6B in Spanish retrieval.
- It lives in the `embeddings` group of `llama-swap.yml` (`swap: false`, `exclusive: false`, `persistent: true`), so chat requests do not unload it.
- Open WebUI uses it for documents through `OPENWEBUI_EMBEDDING_ENGINE=openai` and `OPENWEBUI_EMBEDDING_MODEL=bge-m3` in `host/iardo-macmini/.env`.
- Documents uploaded before this change must be indexed again, vectors from another model do not match.

#### Install

Versions are pinned in `serv/llamacpp/install-macos.sh`, llama.cpp `b13597` and llama-swap `v286`, both with sha256.
Homebrew has no llama.cpp bottle for macOS 14, so the release binaries are used instead.

```bash
cd /Users/iardo/Server/srv-kube/serv/llamacpp
bash install.sh
python3 models.py
```

- `install.sh` detects macOS and runs `install-macos.sh`.
- Verified on macOS 14.3, `llama-server` reports `build 13597` and `llama-swap` `v286`.
- It creates `~/llms/llama.cpp`, `~/llms/bin/llama-swap` and `~/llms/models/llamacpp`.
- `models.py` downloads about 15 GB of models, it resumes if interrupted.

#### Known problems

- Never load or restart the agent over SSH, `launchctl bootstrap` from an SSH session can fail with `Input/output error` right after a `bootout`, wait a few seconds or reboot.
- `Metal` is not available to an SSH session, a `llama-server` test over SSH always fails with `failed to create command queue`, test it in Terminal on the Mac or through llama-swap.
- `logToStdout: both` in `llama-swap.yml` puts the `llama-server` output in `/tmp/llama-swap.log`, without it a startup failure only shows `upstream command exited prematurely`.
- llama.cpp `b13598` and later do not find the GPU on macOS 14.3, `--list-devices` shows an empty name and `0 MiB`, `b13597` is the last build that works.
  - Pinned in `serv/llamacpp/install-macos.sh`, check a newer build with `llama-server --list-devices`, it must print `MTL0: Apple M1`.
- The first request to a model takes about 50 seconds, the model is read from the external disk, `qwen3.5-9b` then answers at about 11 tokens per second.
- The Full Disk Access permission is tied to the path of the binary, `~/llms/llama.cpp/llama-server` and `~/llms/bin/llama-swap` are stable symlinked paths, do not authorize the versioned folder.
- Homebrew compiles packages without a macOS 14 bottle, stop it with `pkill -f "brew install"` and look for a release binary, `brew cat` turns on developer mode, undo it with `brew developer off`.
- `Metal` memory: the GPU limit is about 10.7 GB, a 9B at 64k context plus the embeddings model fits, a 12B at long context does not.

#### Models

Defined in `host/iardo-macmini/data/llamacpp/models.yml` (downloads) and `llama-swap.yml` (how each one starts).

| Id                   | File                                   | Context | Vision | Thinking | Speed         |
| -------------------- | -------------------------------------- | ------- | ------ | -------- | ------------- |
| `qwen3.5-9b`         | `qwen3.5-9B-Q4_K_S.gguf`               | 32768   | yes    | yes      | 11 tok/s      |
| `qwen3.5-9b-fast`    | same file as `qwen3.5-9b`              | 65536   | yes    | no       | 11 tok/s      |
| `qwen3.5-9b-heretic` | `qwen3.5-9B-heretic-Q4_K_S.gguf`       | 32768   | yes    | yes      | 11 tok/s      |
| `qwen3.5-4b`         | `qwen3.5-4B-Q4_K_S.gguf`               | 32768   | yes    | no       | 20 tok/s      |
| `gemma-3-12b`        | `gemma-3-12b-it-heretic-IQ4_NL.gguf`   | 16384   | yes    | no       | 8 tok/s       |
| `bge-m3`             | `bge-m3-Q8_0.gguf`                     | 8192    | no     | no       | embeddings    |

- Thinking off is `--chat-template-kwargs '{"enable_thinking":false}'`, the same file serves both Qwen 9B entries, only one is loaded at a time.
- `heretic` models are modified to refuse almost nothing, `qwen3.5-9b-heretic` is from mradermacher (`Heretic-ARA-v2`, `i1-Q4_K_S`).
- Reading a prompt runs at about 78 tok/s on the 9B, an agent prompt of 14k tokens takes about 3 minutes the first time.
- The first request after switching models takes about 50 seconds, the model is read from the external disk.
- `phi-4-mini-reasoning` was removed, it only does math, answers in English and prints `\boxed{}`.
- Without a system prompt Qwen can say it is Gemma or made by Google, it is not a bug, a system prompt fixes it.

#### Models disk

- The models live on the external disk `luna` (120 GB APFS, USB, mounted at `/Volumes/luna`), so they do not use the limited system disk.
- `~/llms/models/llamacpp` is a symlink to `/Volumes/luna/llms/models/llamacpp`, nothing else in the repo knows about the disk.
- To move to a bigger disk, copy that folder there and repoint the symlink.

```bash
mkdir -p /Volumes/luna/llms/models/llamacpp ~/llms/models
ln -s /Volumes/luna/llms/models/llamacpp ~/llms/models/llamacpp
```

- Run this before `models.py`, `install-macos.sh` keeps the symlink as it is.
- If the disk is not mounted when a model loads, llama-swap fails that request and works again once the disk is back.

#### OpenCode

- A terminal agent, it is installed on the Mac and talks to llama-swap on `127.0.0.1:8080`.
- `host/iardo-macmini/data/opencode/install.sh` installs the official release `2.5.1` (sha256 checked) into `/opt/homebrew/bin` and links `opencode.json` into `~/.config/opencode`.
- `brew install opencode` is not used, there is no bottle for macOS 14 and Homebrew compiles it with Rust, Zig and Bun.
- Default model `qwen3.5-9b-fast`, small model `qwen3.5-4b`, change them in `host/iardo-macmini/data/opencode/opencode.json`.
- Over SSH use `opencode run --standalone "..."`, without it the background service hangs.

#### OpenHands

- Version `agent-canvas:1.16.0`, settings live in `serv/openhands/conf`, mounted at `/home/openhands/.openhands`.
- Connection (Settings > LLM > Provider connections): name `llamacpp`, type `openai`, base URL `http://host.docker.internal:8080/v1`, API key `none`.
- One LLM profile per model (Settings > LLM > Add LLM Profile), all with that connection, Timeout `600`, Retries `2`:

| Profile              | Custom Model                   | Max Input Tokens |
| -------------------- | ------------------------------ | ---------------- |
| `qwen3.5-9b`         | `openai/qwen3.5-9b`            | 28000            |
| `qwen3.5-9b-fast`    | `openai/qwen3.5-9b-fast`       | 60000            |
| `qwen3.5-9b-heretic` | `openai/qwen3.5-9b-heretic`    | 28000            |
| `qwen3.5-4b`         | `openai/qwen3.5-4b`            | 28000            |

- Max Input Tokens is the model context minus a margin, the Custom Model field accepts any text, the selector only lists known models.
- `gemma-3-12b` works in chat but it is weak calling tools, it is not used as an agent.
- Agent profile `default` (Settings > Agent): Agent `OpenHands`, LLM profile one of the above, the profile is the model a new chat uses.
- A fresh install starts with the Claude Code agent selected globally, chats fail with `ACP error: [-32000] Authentication required`.
  - The chat reads the global `agent_settings` of `settings.json`, not the profile.
  - It also needs `agent_context` as an object, with `null` the app answers `409` and shows a loop of "Help improve OpenHands" and "Your LLM isn't set up".
  - `serv/openhands/task/task-set-agent.sh` fixes both on every deploy (`pre_deploy`), it only touches the file when something is wrong and then restarts `openhands-web`.
  - On the very first deploy `settings.json` does not exist yet, open the UI once and deploy again.
- An agent turn sends about 14k tokens before any work, with the 28k limit a small task already uses half, use `qwen3.5-9b-fast` for more room.

#### Web search

- `serv/searxng` runs SearXNG with the JSON format on, port `SEARXNG_WEB_HTTP` (`23000`), route `searxng.macmini.iardo.home`.
- The route has no login, this host has no Tinyauth.
- Open WebUI uses it through `OPENWEBUI_WEB_SEARCH_ENGINE=searxng` and `OPENWEBUI_SEARXNG_QUERY_URL=http://host.docker.internal:23000/search?q=<query>`.
- The search is a feature of Open WebUI, the model only reads the results, it must support tool calls or good instructions.
- Open WebUI keeps its settings in its database after the first start and then ignores these variables, `serv/openwebui/task/task-set-config.sh` copies them into the database on every deploy and restarts the container.
- `llama-swap` refuses more than 10 requests at once for a model, so Open WebUI sends 4 embeddings at a time, set by `OPENWEBUI_EMBEDDING_CONCURRENT_REQUESTS`.
  - With no limit a web search fails with `429 Too many requests` while it makes the embeddings.
- Gemma 3 needs `Function Calling` as `Legacy` in its model settings of Open WebUI to search the web, set by hand, it lives in the database.
- The DNS name `searxng.macmini.iardo.home` needs its own record in pfSense, and Chrome may need `chrome://net-internals/#sockets` > Flush socket pools after a failed lookup.

Done when every model of the table answers, and Open WebUI, OpenHands and ZeroClaw use it.

## Phase 8, test machine

### Tart

- Tart runs a macOS virtual machine to test the setup of this host without touching the real system.
- It is installed from its GitHub release, the Homebrew formula depends on `softnet`, which needs macOS Tahoe.
  - `brew upgrade` does not update it.
- The installer declares it as `dev/tart`, linked as `~/.local/bin/tart`, the commands below are the install done by hand before that.
  - `TART_HOME` is still set by hand, it names the external disk.
- Its images and virtual machines live in `/Volumes/luna/tart`, set by `TART_HOME`.
- The `openai/tools` tap and the `brew trust` of `tart` and `softnet` were left in place, nothing uses them.

```bash
curl -fsSLO https://github.com/openai/tart/releases/download/2.43.0/tart.tar.gz
shasum -a 256 tart.tar.gz
mkdir -p ~/Applications /Volumes/luna/tart
tar -xzf tart.tar.gz -C ~/Applications tart.app
echo 'export PATH="$HOME/Applications/tart.app/Contents/MacOS:$PATH"' >> ~/.zprofile
echo 'export TART_HOME=/Volumes/luna/tart' >> ~/.zprofile
source ~/.zprofile
```

- The checksum must match the `sha256` of the formula in the tap.

The test machine is a clean Sonoma image with 4 CPUs, 4 GB and a 50 GB disk, the download is about 21 GB:

```bash
tart clone ghcr.io/cirruslabs/macos-sonoma-vanilla:latest dotfiles-test
tart set dotfiles-test --memory 4096
```

Daily commands:

```bash
tart run --no-graphics dotfiles-test
tart ip dotfiles-test
tart stop dotfiles-test
tart list
```

- `tart run` stays in the foreground, run the others from a second session.
- Verified on 2026-12-24, it boots over SSH without a screen and its port 22 answers.
- The memory is shared with Colima and llama-swap, only 21% was free with the virtual machine running, stop it after testing.

Done when the test machine boots and answers on port 22.

## Pending

| Item                                                                                        | Why                                                       |
|---------------------------------------------------------------------------------------------|-----------------------------------------------------------|
| Apply the installer on the real machine                                                     | Phase 2, see Installer                                    |
| Check whether the Stack leaves `DOWN` after the `DOCKER_HOST` and `ignore_services` changes | Phase 4, not checked                                      |
| Confirm which Server tuning commands were applied                                           | Phase 5, only Wi-Fi and Bluetooth are known to be off     |
| Deploy `serv/searxng` and check the web search of Open WebUI                                | Phase 7, not tried                                        |
| Confirm ZeroClaw answers after the next Deploy                                              | Phase 7, the live fix was made with `zeroclaw config set` |
| Index again the documents uploaded to Open WebUI before `bge-m3`                            | Phase 7, vectors of another model do not match            |
| Check the phases marked `done` against the machine                                          | It did not answer over SSH on 2026-12-29                  |

## Notes

### Reference

#### Diagnosis

- `failed to connect to the docker API` with `docker.sock: no such file or directory` means Colima is not running.
  - Read `/tmp/colima.log`, and check the daemon with `sudo launchctl print system/dev.colima`.
- `Cannot connect` or `Connection refused` on port `9120` means Periphery is not listening.
  - Read `/tmp/periphery.log`, a `Permission denied` on `/etc/komodo/keys/periphery.key` means `PERIPHERY_ROOT_DIRECTORY` is missing.
  - Check the port with `sudo lsof -iTCP -sTCP:LISTEN -nP | grep periphery`, it must show `*:9120`.
- `Bootstrap failed: 5: Input/output error` is a race with `bootout`, wait a few seconds and run `bootstrap` again.
  - Run `plutil -lint` on the plist first, and keep `root:wheel` and `644` on it.
- `declare: -A: invalid option` comes from the bash 3.2 that ships with macOS, install a newer one with `brew install bash`.
- `empty compose file` means the Stack points to the host `docker-compose.yml`, which is only `include: []`, it must point to `komodo-dpl.yml`.
- `error gathering device information while adding custom device "/dev/sda"` comes from `beszel-agent`, the disk does not exist inside the virtual machine.
- `no matching manifest for linux/arm64/v8` means the image has no arm64 build.
  - Compose stops at the first one, the other images show as `Interrupted`.
- `sha256sum: command not found` is because macOS has `shasum` instead.
- The Stack shows `DOWN` and the images show `Unknown` after a good Deploy when Periphery cannot reach the Docker socket.
  - The log says `Failed to connect to docker api ... Socket not found: /var/run/docker.sock`, set `DOCKER_HOST` in the plist.

#### Maintenance

- Mole (`mo`) is the cleanup and analysis tool, its source is https://github.com/tw93/Mole.
- Always read what Mole proposes to delete before confirming.
- Never delete by hand a whole `Application Support`, `CoreSimulator/Devices` or a system library folder.

```bash
mo
mo analyze
mo clean
mo optimize
mo status
mo uninstall
```

First analysis of the disk, before any cleanup:

| Place                | Size       |
| -------------------- | ---------- |
| Applications         | 11.9 GB    |
| Home                 | 17.0 GB    |
| Homebrew cache       | 103.8 MB   |
| Old downloads (90d+) | 292.8 MB   |
| System Library       | 10.4 GB+   |
| System logs          | 1.4 MB     |
| User Library         | 13.0 GB    |
| Xcode simulators     | 201.8 MB   |

- The free space at that point was 166.6 GB.
- Inside the user library the big folders were Developer (7.2 GB), Application Support (4.1 GB) and Caches (826.3 MB).

Cleanup that was run once on this machine:

```bash
brew cleanup -s
rm -rf ~/Library/Developer/Xcode/DerivedData/*
find "$HOME/Library/Caches" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
find "$HOME/Library/Logs" -type f -mtime +30 -delete
xcrun simctl delete unavailable
```

- `brew cleanup -s` freed about 47 MB.
- The `DerivedData` pattern matched nothing, zsh only reported it.

Xcode leftovers, closing Xcode and Simulator first:

```bash
rm -rf "$HOME/Library/Developer/Xcode/iOS DeviceSupport/iPad11,6 17.3.1 (21D61)"
rm -rf "$HOME/Library/Developer/CoreSimulator/Caches/"*
xcrun simctl list devices
```

- The device support folder held the symbols of one iPad (3.6 GB), the simulator caches were 2.9 GB.
- The 11 simulators stayed registered, all `Shutdown`, which is normal.
- `~/Library/Developer` went from 6.7 GB to 210 MB, about 6.5 GB recovered.

Check the result:

```bash
df -h /
du -sh ~/Library/Caches ~/Library/Developer ~/Library/Logs 2>/dev/null
```

- After the cleanup the disk showed 228 GiB size, 9.4 GiB used, 162 GiB free.
- The caches were 39 MB and the logs 224 KB.
