#!/bin/zsh

# KEYBINDINGS
# --------------------
bindkey '^[[1;5C' forward-word
bindkey '^[[1;5D' backward-word

# Default WORDCHARS counts - and / as part of a word, so ctrl+arrows skip whole branch names
WORDCHARS=''
