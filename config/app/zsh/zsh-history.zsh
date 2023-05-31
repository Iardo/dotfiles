#!/bin/zsh

# HISTORY
# --------------------
# Atuin is the main history. Without it, failed commands stay in the session
# history (up arrow) but are not written to $HISTFILE.
autoload -U add-zsh-hook

last_command_line=""

history_hold_command() {
  last_command_line="${1%%$'\n'}"
  return 2
}

history_save_if_succeeded() {
  local exit_code=$?
  if (( exit_code == 0 )) && [[ -n $last_command_line ]]; then
    print -sr -- "$last_command_line"
  fi
  last_command_line=""
}

# https://github.com/atuinsh/atuin
if command -v atuin >/dev/null 2>&1; then
  eval "$(atuin init zsh)"
else
  add-zsh-hook zshaddhistory history_hold_command
  add-zsh-hook precmd history_save_if_succeeded
fi

# SUGGESTIONS
# --------------------
# The push of the current branch is offered from git alone, until something else is typed.
# It goes after atuin, which puts itself first.
_zsh_autosuggest_strategy_git_branch() {
  emulate -L zsh
  typeset -g suggestion=
  local line=$1
  [[ $line == git* ]] || return
  if [[ 'git push' == "$line"* ]]; then
    line='git push'
  elif [[ 'git pull' == "$line"* ]]; then
    line='git pull'
  elif [[ ! $line =~ '^git (push|pull) ' ]]; then
    return
  fi
  local branch=$(git branch --show-current 2>/dev/null)
  [[ -n $branch ]] || return
  local words=(${=line}) base flag
  base="git $words[2]"
  # A flag still being typed is left to the history.
  for flag in ${words:2}; do
    [[ $flag == -* ]] || break
    [[ $flag == (-f|-u) || $line == *" $flag "* ]] || return
    base+=" $flag"
  done
  suggestion="$base origin $branch"
}
ZSH_AUTOSUGGEST_STRATEGY=(git_branch $ZSH_AUTOSUGGEST_STRATEGY)

# The plugin keeps a suggestion while the typed text matches it, without asking again.
# A push taken from the history at `g` would stay for the whole line, so git lines ask every time.
if [[ -n $functions[_zsh_autosuggest_modify] && $functions[_zsh_autosuggest_modify] != *_plugin* ]]; then
  functions -c _zsh_autosuggest_modify _zsh_autosuggest_modify_plugin
  _zsh_autosuggest_modify() {
    _zsh_autosuggest_modify_plugin "$@"
    local retval=$?
    [[ $BUFFER == git* ]] && _zsh_autosuggest_fetch
    return $retval
  }
fi
