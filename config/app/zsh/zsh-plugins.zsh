#!/bin/zsh

# PLUGINS
# --------------------
PATH_PLUGINS=$HOME/.local/share/zsh/plugins
plugins=(
  zsh-git
  zsh-autosuggestions
  zsh-completions
  zsh-syntax-highlighting
)

for plugin in $plugins; do
  for initscript in $plugin.zsh $plugin.plugin.zsh git.plugin.zsh; do
    if [[ -f $PATH_PLUGINS/$plugin/$initscript ]]; then
      source $PATH_PLUGINS/$plugin/$initscript
      break
    fi
  done
done

# CLEANUP
# --------------------
unset plugins
unset plugin
unset initscript

# CONFIGS
# --------------------
ZSH_AUTOSUGGEST_STRATEGY=(history completion)
ZSH_HIGHLIGHT_HIGHLIGHTERS+=()
