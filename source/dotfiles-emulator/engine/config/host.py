from pathlib import Path

import yaml

FOLDERS_HOST = ("host", "docs/samples")


def host_platform(repo: Path, host: str) -> str:
    """
    The `platform` of a manifest, or of the one it extends, empty when no such host has it.
    """
    seen = set()
    while host and host not in seen:
        seen.add(host)
        manifests = [repo / folder / host / "manifest.yml" for folder in FOLDERS_HOST]
        manifest = next((path for path in manifests if path.is_file()), None)
        data = yaml.safe_load(manifest.read_text(encoding="utf-8")) if manifest else None
        if not data:
            return ""
        if "platform" in data:
            return data["platform"]
        host = data.get("extends")
    return ""
