# Writing Rules

- A folder the catalog names in `C:/Program Files` or `C:/Program Files (x86)` starts with a capital letter.
- A docstring opens and closes following the neighboring docstrings of the same file.
- Any text written for this repo, a skill file included, must be checked against `llm-code` and `llm-general` before the change is done.
- Catalog files have two blank lines between platform blocks (`gnu`, `mac`, `win`).
- `llm-code` and `llm-general` are global skills under `~/.claude/skills/`, not part of this repo.
  - A machine without them must create them there first.
