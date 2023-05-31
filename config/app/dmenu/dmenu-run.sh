#!/usr/bin/env bash

# dmenu_run only lists what is on the PATH, and flatpak apps export their launchers to this folder
export PATH=$PATH:$HOME/.local/share/flatpak/exports/bin

# dmenu has no config file, so its colors and font live here
exec dmenu_run \
  -fn 'Iosevka Custom:size=12' \
  -nb '#000000' \
  -nf '#FFFFFF' \
  -sb '#000000' \
  -sf '#b8ff3d'
