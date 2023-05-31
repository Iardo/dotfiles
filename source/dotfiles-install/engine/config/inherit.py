from fnmatch import fnmatch

from engine.config.schema import check_keys, text_list
from engine.globals.errors import ConfigError

KEYS_NAMED = ("apps", "hw", "sys", "dev", "npm", "ignore")
KEYS_SCALAR = ("machine_label", "machine_name", "platform", "distribution", "shell")
KEYS_RAW = {*KEYS_NAMED, *KEYS_SCALAR, "etc", "hooks", "extends", "exclude"}


def resolve(raws: dict, host_id: str, trail: tuple = ()) -> dict:
    """The manifest of a host with everything it extends already merged and its exclusions applied."""
    raw = raws[host_id]
    where = f"host/{host_id}/manifest.yml"
    check_keys(raw, KEYS_RAW, where)

    base = {}
    parent = raw.get("extends")
    if parent is not None:
        if parent in (*trail, host_id):
            raise ConfigError(f"{where}: extends makes a loop through '{parent}'")
        if parent not in raws:
            raise ConfigError(f"{where}: extends '{parent}', which is not a host with a manifest")
        base = resolve(raws, parent, (*trail, host_id))

    merged = _merge(base, raw, where)
    return _exclude(merged, raw.get("exclude"), where)


def _merge(base: dict, raw: dict, where: str) -> dict:
    merged = dict(base)
    for key in KEYS_SCALAR:
        if key in raw:
            merged[key] = raw[key]
    for key in KEYS_NAMED:
        added = text_list(raw.get(key), f"{where}: {key}")
        current = list(merged.get(key, []))
        merged[key] = current + [item for item in added if item not in current]
    merged["etc"] = _merge_etc(merged.get("etc", []), raw.get("etc") or [])
    merged["hooks"] = {**merged.get("hooks", {}), **(raw.get("hooks") or {})}
    return merged


def _merge_etc(base: list, added: list) -> list:
    """An entry replaces the inherited one that has the same destination, so two never fight over a file."""
    taken = {_destination(entry) for entry in added}
    return [*(entry for entry in base if _destination(entry) not in taken), *added]


def _destination(entry: dict) -> str:
    return str(entry.get("dest") or f"/etc/{entry.get('path')}")


def _exclude(merged: dict, exclude: object, where: str) -> dict:
    """Removes entries by name or glob pattern, an etc entry is matched by its path."""
    if exclude is None:
        return merged
    if not isinstance(exclude, dict):
        raise ConfigError(f"{where}: exclude must map a section to patterns")
    check_keys(exclude, {*KEYS_NAMED, "etc"}, f"{where}: exclude")

    kept = dict(merged)
    for section, patterns in exclude.items():
        patterns = text_list(patterns, f"{where}: exclude.{section}")
        if section == "etc":
            kept["etc"] = [e for e in kept["etc"] if not _matches(str(e.get("path") or e.get("dest") or ""), patterns)]
        else:
            kept[section] = [i for i in kept[section] if not _matches(i, patterns) and not _matches(i.partition("@")[0], patterns)]
    return kept


def _matches(name: str, patterns: tuple) -> bool:
    return any(fnmatch(name, pattern) for pattern in patterns)
