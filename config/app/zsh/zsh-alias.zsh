#!/bin/zsh

# COMMANDS
# --------------------
alias claude="claude --dangerously-skip-permissions"
alias df="df --human-readable --print-type"
alias hl="hyprctl"
alias ll="ls -lah"
alias ls="ls -lah"
alias lsblk="lsblk -o NAME,TYPE,SIZE,MODEL,MOUNTPOINTS"

# SHELL
# --------------------
# The installer writes where the repo is, the usual folder is for machines it has not run on.
dotfiles-repo() {
  local repo="$(sed -n 's/^repo = //p' "$HOME/.config/dotfiles/config.ini" 2>/dev/null)"
  echo "${repo:-$HOME/works/iardo/software/gitrepo/dotfiles}"
}

dotfiles-sync() {
  local DIR_DOTFILES="$(dotfiles-repo)"
  "$DIR_DOTFILES/source/dotfiles-install/main.py" "$@"
}

specs-sync() {
  local DIR_DOTFILES="$(dotfiles-repo)"
  "$DIR_DOTFILES/source/dotfiles-sync/main.py" specs "$@"
}

backups-sync() {
  local DIR_DOTFILES="$(dotfiles-repo)"
  "$DIR_DOTFILES/source/dotfiles-sync/main.py" backups "$@"
}

bruno-sync() {
  local DIR_DOTFILES="$(dotfiles-repo)"
  "$DIR_DOTFILES/source/dotfiles-sync/main.py" bruno "$@"
}

alias clrhistory="rm -f ~/.zsh_history"
alias cfgreload="source ~/.zshrc"
alias cfgeditor="$EDITOR ~/.zshrc"

# CONFIG
# --------------------
alias config-hyprland="$EDITOR ~/.config/hypr/hyprland.conf"
alias config-nix="sudo $EDITOR /etc/nixos/configuration.nix"
alias config-waybar-css="$EDITOR ~/.config/waybar/style.css"
alias config-waybar="$EDITOR ~/.config/waybar/config.jsonc"

# SYSTEM
# --------------------
alias update-udev="sudo udevadm control --reload-rules && sudo udevadm trigger"

# SERVICES
# --------------------
alias service-errors="journalctl -f"
alias service-status="systemctl status"

# GIT
# --------------------
alias gs='git status'
alias gp='git pull'
alias gph='git push'
alias gau='git add --update'
alias gc='git commit -m'
alias gca='git commit -v -a'
alias gb='git branch'
alias gba='git branch -a'
alias gco='git checkout'
alias gcob='git checkout -b'
alias gcot='git checkout -t'
alias gcotb='git checkout --track -b'
alias glog='git log'
alias glogp='git log --pretty=format:"%h %s" --graph'
alias gfo='git fetch origin'

# DOCKER
# --------------------
# @see: https://hackernoon.com/handy-docker-aliases-4bd85089a3b8
alias dk='docker'
alias dkl='docker logs'
alias dklf='docker logs -f'
alias dkc="docker compose"
alias dkf="docker compose -f docker-compose.yml"
alias dki='docker images'
alias dks='docker service'
alias dkrm='docker rm'
alias dkflush='docker rm `docker ps --no-trunc -aq`'
alias dkflushforce='docker rmi $(docker images --filter "dangling=true" -q --no-trunc)'
alias dkt='docker stats --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}"'
alias dkps='docker ps --format "table {{.Names}}\t{{.Ports}}\t{{.Status}}" | (read -r; printf "%s\n" "$REPLY"; sort -k 1)'

# NIX
# --------------------
alias nix-shell="nix-shell --command zsh"

# GTK
# --------------------
alias dbeaver="GTK_THEME=elementary:light dbeaver"
alias kompare="GTK_THEME=elementary:light kompare"
alias waybar-debug="GTK_DEBUG=interactive waybar"
