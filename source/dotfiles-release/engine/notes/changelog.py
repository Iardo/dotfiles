import re

HEADING = "# Changelog"
UNRELEASED = "## [Unreleased]"
PLACEHOLDER = "TODO"


def section(text: str, version: str) -> str | None:
    """The body under `## [<version>] - <date>`, None when it is missing, empty or still the placeholder."""
    pattern = re.compile(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)
    match = pattern.search(text)
    if not match:
        return None
    body = match.group(1).strip()
    return None if body in ("", PLACEHOLDER) else body


def stub(text: str, version: str, date: str) -> str:
    """Adds an empty section for the version under the unreleased one, newest first."""
    match = re.search(rf"^{re.escape(UNRELEASED)}\n.*?(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    if not match:
        raise ValueError(f"the changelog needs a '{UNRELEASED}' line")
    head = text[:match.end()].rstrip("\n")
    return f"{head}\n\n## [{version}] - {date}\n\n{PLACEHOLDER}\n\n{text[match.end():]}".rstrip("\n") + "\n"
