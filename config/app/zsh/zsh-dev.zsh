#!/bin/zsh

# PATH
# --------------------
# also in zprofile for the graphical session, a non login terminal like VS Code never reads it
typeset -U path
path=($HOME/.local/bin $HOME/bin $path)
# The installer writes where the repo is.
DOTFILES_REPO="$(sed -n 's/^repo = //p' "$HOME/.config/dotfiles/config.ini" 2>/dev/null)"
if [ -n "$DOTFILES_REPO" ]; then export PATH="$PATH:$DOTFILES_REPO/static/scripts"; fi
unset DOTFILES_REPO
# export MANPATH=$MANPATH:/usr/local/man

# CONFIG
# --------------------
# Compilation flags
# export ARCHFLAGS="-arch x86_64"

# ALIAS
# --------------------
alias uuid='uuidgen | tr "[:upper:]" "[:lower:]"'
alias npml='npm list -g --depth=0'
alias phpm='php -m'
alias pipl='pip freeze'
alias rubl='gem query --local'

# CUDA
# --------------------
cuda_bin=(/usr/local/cuda-*/bin(N[-1]))
if [[ -n $cuda_bin ]]; then export PATH=$PATH:$cuda_bin; fi
unset cuda_bin

# DENO
# --------------------
if [ -e ~/.deno/env ]; then source ~/.deno/env; fi

# DIRENV
# --------------------
if command -v direnv >/dev/null; then eval "$(direnv hook zsh)"; fi

# GO
# --------------------
export GOPATH=$HOME/.config/go

# PHP
# --------------------
export COMPOSER_MEMORY_LIMIT=-1

# PYTHON
# --------------------
if [[ "$OSTYPE" == darwin* ]]; then
  alias python=/usr/local/bin/python3
  alias pip=/usr/local/bin/pip3
else
  alias python=python3
  alias pip=pip3
fi

# RUST
# --------------------
if [ -d ~/.cargo/bin ]; then export PATH=$PATH:$HOME/.cargo/bin; fi

# SSH
# --------------------
if [ -z "$SSH_AUTH_SOCK" ] && [ -S "/run/user/$UID/gcr/ssh" ]; then export SSH_AUTH_SOCK="/run/user/$UID/gcr/ssh"; fi

# ZELLIJ
# --------------------
dev() {
  local session_name="dev-${PWD:t}"
  if [[ -n "$ZELLIJ" ]]; then
    zellij action new-tab --layout dev --cwd "$PWD" --name main
  else
    zellij attach --create "$session_name" options --default-layout dev
  fi
}
