#!/usr/bin/env bash
# gcr only finds the keys that sit directly in ~/.ssh, so every file under ~/.ssh/host gets a link there with the same name.
# A file that already has that name is never replaced.

set -eu

DIR_SSH="$HOME/.ssh"
DIR_HOST="$DIR_SSH/host"

for link in "$DIR_SSH"/*; do
    if [ -L "$link" ] && [ ! -e "$link" ] && [[ "$(readlink "$link")" == "$DIR_HOST/"* ]]; then
        rm "$link"
    fi
done

find "$DIR_HOST" -type f | while read -r file; do
    link="$DIR_SSH/${file##*/}"
    if [ -L "$link" ]; then
        ln -sfn "$file" "$link"
    elif [ -e "$link" ]; then
        echo "skipped, the name is taken by a real file: $link" >&2
    else
        ln -s "$file" "$link"
    fi
done
