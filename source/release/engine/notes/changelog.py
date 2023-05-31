import re

HEADING = "# Changelog"
PLACEHOLDER = "TODO"


def section(text: str, version: str) -> str | None:
    """The body under `## <version>`, None when it is missing, empty or still the placeholder."""
    pattern = re.compile(rf"^## {re.escape(version)}[^\n]*\n(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)
    match = pattern.search(text)
    if not match:
        return None
    body = match.group(1).strip()
    return None if body in ("", PLACEHOLDER) else body


def stub(text: str, version: str) -> str:
    """Adds an empty section for the version right under the heading, newest first."""
    head, separator, rest = text.partition(f"{HEADING}\n")
    if not separator:
        raise ValueError(f"the changelog needs a '{HEADING}' line")
    return f"{head}{separator}\n## {version}\n\n{PLACEHOLDER}\n{rest}"
