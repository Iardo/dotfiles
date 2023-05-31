#!/bin/zsh

# REPOS
# --------------------
# Entering a repo says if it is behind its remote, once until another one is entered.
REPOS_LAST=""

repos-check() { python3 "$DOTFILES_REPO/static/scripts/repos-check.py" "$@" }

repos-enter() {
  local top=$PWD
  while [[ -n $top && ! -e $top/.git ]]; do top=${top%/*}; done
  if [[ $top != "$REPOS_LAST" ]]; then
    REPOS_LAST=$top
    if [[ -n $top ]]; then repos-check --here; fi
  fi
}

if [ -n "$DOTFILES_REPO" ]; then
  autoload -U add-zsh-hook
  add-zsh-hook chpwd repos-enter
  repos-enter
fi
