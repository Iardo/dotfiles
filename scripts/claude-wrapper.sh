#!/usr/bin/env bash
# The VS Code extension only reads claudeCode.environmentVariables from the user settings, so a per-project value is ignored.
# It starts claude through this wrapper, which picks the account from the folder the session runs in.

set -eu

if [[ "$PWD" == "$HOME/works/rootstack" || "$PWD" == "$HOME/works/rootstack/"* ]]; then
    export CLAUDE_CONFIG_DIR="$HOME/.claude-rootstack"
fi

exec "$@"
