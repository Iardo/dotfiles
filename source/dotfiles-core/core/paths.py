from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def cache(repo: Path, module: str) -> Path:
    return repo / ".cache" / module


def module(repo: Path, name: str) -> Path:
    return repo / "source" / f"dotfiles-{name}"
