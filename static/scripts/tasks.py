#!/usr/bin/env python3

# Lists what is left to do in a repository, from `docs/plans`, `docs/specs` and `docs/todo.md`.
# Run it anywhere inside the repository, or give it a folder. What is done shows only with `--all`.

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

CLOSED = ("archived", "done")
ORDER = ("in-progress", "qa", "review", "blocked", "on-hold", "todo", "done", "archived")


@dataclass
class Entry:
    status: str
    kind: str
    title: str
    progress: str = ""
    pending: list = field(default_factory=list)


def find_root(start: Path) -> Path:
    for folder in (start, *start.parents):
        if (folder / ".git").exists() or (folder / "docs").is_dir():
            return folder
    return start


def front_matter(text: str) -> dict:
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        return {}
    pairs = (line.partition(":") for line in match[1].splitlines())
    return {key.strip(): value.strip().strip('"') for key, _, value in pairs}


def table_rows(text: str, heading: str = "") -> list:
    """The rows of the first table of a section, or of the whole text without a heading, as dicts."""
    if heading:
        parts = re.split(rf"^## {re.escape(heading)}\s*$", text, maxsplit=1, flags=re.MULTILINE)
        if len(parts) < 2:
            return []
        text = re.split(r"^## ", parts[1], maxsplit=1, flags=re.MULTILINE)[0]

    rows = []
    for line in text.splitlines():
        if line.startswith("|"):
            rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
        elif rows:
            break
    return [dict(zip(rows[0], row)) for row in rows[2:]] if len(rows) > 2 else []


def progress(rows: list, column: str, value: str, unit: str) -> str:
    if not rows:
        return ""
    return f"{sum(row.get(column, '').lower() == value for row in rows)}/{len(rows)} {unit}"


def read_plan(path: Path) -> Entry:
    text = path.read_text(encoding="utf-8")
    meta = front_matter(text)
    return Entry(
        status=meta.get("status", "todo"),
        kind="plan",
        title=meta.get("title", path.stem),
        progress=progress(table_rows(text, "Phases"), "Status", "done", "phases"),
        pending=[row.get("Item", "") for row in table_rows(text, "Pending")],
    )


def read_spec(path: Path) -> Entry:
    text = path.read_text(encoding="utf-8")
    meta = front_matter(text)
    name = meta.get("id", path.parent.name)
    return Entry(
        status=meta.get("status", "todo"),
        kind="spec",
        title=f"{name} {meta.get('title', '')}".strip(),
        progress=progress(table_rows(text, "Acceptance criteria"), "Done", "yes", "criteria"),
    )


def read_todo(path: Path) -> list:
    if not path.is_file():
        return []
    rows = table_rows(path.read_text(encoding="utf-8"))
    return [Entry(status=row.get("Status", "todo"), kind="task", title=row.get("Task", "")) for row in rows]


def collect(root: Path) -> list:
    docs = root / "docs"
    entries = [read_plan(path) for path in sorted(docs.glob("plans/*.md"))]
    entries += [read_spec(path) for path in sorted(docs.glob("specs/*/*-spec.md"))]
    entries += read_todo(docs / "todo.md")
    return sorted(entries, key=lambda entry: ORDER.index(entry.status) if entry.status in ORDER else len(ORDER))


def render(entries: list) -> str:
    lines = []
    for entry in entries:
        line = f"{entry.status:<12} {entry.kind:<5} {entry.title}"
        lines.append(f"{line}  ({entry.progress})" if entry.progress else line)
        lines += [f"{'':<19}- {item}" for item in entry.pending]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="List the plans, specs and tasks left to do in a repository.")
    parser.add_argument("path", nargs="?", default=".", help="a folder of the repository, default: the current one")
    parser.add_argument("-a", "--all", action="store_true", help="also list what is done or archived")
    args = parser.parse_args()

    entries = collect(find_root(Path(args.path).resolve()))
    shown = [entry for entry in entries if args.all or entry.status not in CLOSED]
    print(render(shown) if shown else "nothing left to do")
    return 0


if __name__ == "__main__":
    sys.exit(main())
