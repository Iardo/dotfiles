#!/usr/bin/env bash
# Deletes every Claude Code session of a repo except the ones running right now, after listing them and asking for confirmation.
# The repo is the first argument, or the current folder. A running session has a file <config dir>/sessions/<pid>.json whose process is alive, every ~/.claude* config dir is checked.

set -eu

DIR_CLAUDE="$HOME/.claude"

repo="$(realpath "${1:-$PWD}")"
dir_project="$DIR_CLAUDE/projects/$(printf '%s' "$repo" | sed 's/[^A-Za-z0-9]/-/g')"

if [ ! -d "$dir_project" ]; then
    echo "no sessions for $repo, $dir_project does not exist" >&2
    exit 1
fi

ids_active=" "
for file in "$HOME"/.claude*/sessions/*.json; do
    [ -e "$file" ] || continue
    pid="$(basename "$file" .json)"
    kill -0 "$pid" 2>/dev/null || continue
    id_active="$(grep -o '"sessionId":"[^"]*"' "$file" | sed 's/.*:"\(.*\)"/\1/')"
    echo "running $id_active pid $pid"
    ids_active+="$id_active "
done

to_delete=()
for file in "$dir_project"/*.jsonl; do
    [ -e "$file" ] || continue
    id="$(basename "$file" .jsonl)"
    if [[ "$ids_active" == *" $id "* ]]; then
        echo "keep    $id"
    else
        echo "delete  $id"
        to_delete+=("$id")
    fi
done

if [ "${#to_delete[@]}" -eq 0 ]; then
    echo "nothing to delete"
    exit 0
fi

read -r -p "Delete ${#to_delete[@]} sessions? [y/N] " answer
if [ "$answer" != "y" ]; then
    echo "cancelled"
    exit 0
fi

for id in "${to_delete[@]}"; do
    rm -rf "$dir_project/$id.jsonl" "$dir_project/$id" "$DIR_CLAUDE/session-env/$id"
done
echo "deleted ${#to_delete[@]} sessions"
