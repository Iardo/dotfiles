import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from engine.globals.errors import ConfigError
from engine.globals.paths import Paths
from engine.config.inherit import resolve
from engine.config.schema import check_keys, load_mapping, text, text_list, text_map
from engine.system.platform import platform_for

PLATFORM_BY_SYS = {"linux": "gnu", "darwin": "mac", "win32": "win"}
KEYS_ETC = {"path", "src", "dest", "on_change"}
CATEGORIES_NAMED = ("hw", "sys", "dev")
KEYS_HOST = {"machine_label", "machine_name", "shell", "platform", "distribution", "apps", "npm", "ignore", "etc", "hooks", *CATEGORIES_NAMED}


@dataclass(frozen=True)
class AppRef:
    """An app the host wants, with a version only when it builds from source."""

    name: str
    version: Optional[str] = None

    def __str__(self) -> str:
        return self.name if self.version is None else f"{self.name}@{self.version}"


@dataclass(frozen=True)
class EtcEntry:
    path: Optional[str]
    src: Optional[str]
    dest: Optional[str]
    on_change: Optional[str]


@dataclass(frozen=True)
class Host:
    id: str
    machine_label: str
    platform: str
    distribution: str
    apps: tuple
    etc: tuple
    hooks: dict
    hw: tuple = ()
    sys: tuple = ()
    dev: tuple = ()
    npm: tuple = ()
    ignore: tuple = ()
    machine_name: str = ""
    shell: str = ""

    def named(self) -> list:
        """The entries of every category that is listed by plain name, with their category."""
        return [(category, name) for category in CATEGORIES_NAMED for name in getattr(self, category)]


def load_host(folder: Path, others: Optional[dict] = None) -> Host:
    """Loads one host, `others` holds the raw manifests of the hosts it may extend."""
    raws = {**(others or {}), folder.name: load_mapping(folder / "manifest.yml")}
    return build_host(folder.name, resolve(raws, folder.name))


def build_host(host_id: str, data: dict) -> Host:
    where = f"host/{host_id}/manifest.yml"
    check_keys(data, KEYS_HOST, where)

    platform = text(data, "platform", where)
    rules = platform_for(platform)
    distribution = text(data, "distribution", where)
    if distribution not in rules.distributions:
        raise ConfigError(f"{where}: distribution of platform '{platform}' must be one of {list(rules.distributions)}")
    for feature in ("etc", "shell"):
        if data.get(feature) and feature not in rules.host_features:
            raise ConfigError(f"{where}: '{feature}' does not work on platform '{platform}'")

    hooks = text_map(data.get("hooks"), f"{where}: hooks")
    etc = tuple(_load_etc_entry(raw, where, hooks) for raw in data.get("etc") or [])

    return Host(
        id=host_id,
        machine_label=text(data, "machine_label", where),
        platform=platform,
        distribution=distribution,
        apps=_load_apps(data.get("apps"), where),
        etc=etc,
        hooks=hooks,
        machine_name=text(data, "machine_name", where),
        shell=text(data, "shell", where, required=False) or "",
        npm=_load_names(data.get("npm"), where, "npm"),
        ignore=_load_names(data.get("ignore"), where, "ignore"),
        **{category: _load_names(data.get(category), where, category) for category in CATEGORIES_NAMED},
    )


def _load_names(raw: object, where: str, category: str) -> tuple:
    names = text_list(raw, f"{where}: {category}")
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ConfigError(f"{where}: {category} {repeated} is listed twice")
    return names


def _load_apps(raw: object, where: str) -> tuple:
    apps = []
    for item in text_list(raw, f"{where}: apps"):
        head, separator, version = item[1:].partition("@")
        name = item[:1] + head
        if not name or name == "@" or (separator and not version):
            raise ConfigError(f"{where}: app '{item}' must be 'name' or 'name@version'")
        app = AppRef(name, version or None)
        if app in apps:
            raise ConfigError(f"{where}: app '{item}' is listed twice")
        apps.append(app)
    return tuple(apps)


def _load_etc_entry(raw: object, where: str, hooks: dict) -> EtcEntry:
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: each etc entry must be a mapping")
    check_keys(raw, KEYS_ETC, f"{where}: etc entry")

    has_path = "path" in raw
    has_pair = "src" in raw and "dest" in raw
    if has_path == has_pair or ("path" in raw and ("src" in raw or "dest" in raw)):
        raise ConfigError(f"{where}: etc entry {raw} needs path, or src with dest")

    on_change = raw.get("on_change")
    if on_change is not None and on_change not in hooks:
        raise ConfigError(f"{where}: on_change '{on_change}' is not defined in hooks")

    return EtcEntry(raw.get("path"), raw.get("src"), raw.get("dest"), on_change)


def discover_hosts(paths: Paths) -> dict:
    raws = {}
    folders = [*paths.hosts.iterdir(), *(paths.samples.iterdir() if paths.samples.is_dir() else [])]
    for folder in sorted(folders, key=lambda item: item.name):
        manifest = folder / "manifest.yml"
        if manifest.is_file() and manifest.stat().st_size > 0:
            raws[folder.name] = load_mapping(manifest)
    return {host_id: build_host(host_id, resolve(raws, host_id)) for host_id in raws}


def select_host(hosts: dict, name: Optional[str], platform: str) -> Host:
    """An explicit name wins, then the name the user chose, then the only host of the platform."""
    if name:
        if name not in hosts:
            raise ConfigError(f"unknown host '{name}', available: {sorted(hosts)}")
        return hosts[name]

    matches = [host for host in hosts.values() if host.platform == platform]
    if len(matches) != 1:
        raise ConfigError(f"cannot pick one host for platform '{platform}' from {[h.id for h in matches]}, use --host")
    return matches[0]


def current_platform() -> str:
    return PLATFORM_BY_SYS.get(sys.platform, sys.platform)
