#!/usr/bin/env bash

# The screen is 4K with Xft.dpi 192, TablePlus draws part of its UI at 1x unless GDK_SCALE is set.
# GDK_DPI_SCALE halves the text so it is not scaled twice, and dmenu runs this from the PATH, where ~/.local/bin comes before /usr/local/bin.
export GDK_SCALE=2
export GDK_DPI_SCALE=0.5

exec /usr/local/bin/tableplus "$@"
