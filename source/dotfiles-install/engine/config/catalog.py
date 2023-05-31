from dataclasses import dataclass
from enum import Enum
from typing import Optional

from engine.globals.errors import ConfigError
from engine.globals.paths import Paths
from engine.config.schema import check_keys, load_mapping, text, text_list, text_map

KEYS_APP = {"package", "repo", "requires", "setup", "source", "download", "links", "seeds", "services", "groups", "config"}
KEYS_DOWNLOAD = {"url", "version", "dest", "mode", "extract", "strip", "unpack", "bin"}
KEYS_PACKAGE = {"name", "url", "weak_deps"}
KEYS_SERVICES = {"enable", "start", "disable"}
KEYS_SETUP = {"creates", "command"}
KEYS_REPO = {"file", "dest", "release"}
KEYS_RELEASE = {"name", "url"}
KEYS_SOURCE = {"git", "version", "versions", "prefix", "creates", "bin", "depends", "build", "install"}


class InstallMethod(Enum):
    PACKAGE = "package"
    SOURCE = "source"
    DOWNLOAD = "download"


@dataclass(frozen=True)
class SourceSpec:
    git: str
    version: str
    versions: dict
    prefix: str
    creates: str
    bin: tuple
    depends: dict
    build: tuple
    install: tuple

    def ref(self, version: str) -> str:
        """A version is its own git ref unless the catalog maps it to another one."""
        return self.versions.get(version, version)


@dataclass(frozen=True)
class DownloadSpec:
    """One file fetched from a URL, like a phar or a single binary, or taken out of the archive the URL points to."""

    url: str
    version: str
    dest: str
    mode: str
    extract: Optional[str] = None
    unpack: bool = False
    bin: tuple = ()
    strip: int = 1


@dataclass(frozen=True)
class SetupSpec:
    """A command that runs once and is done when the file it creates exists, for what a package leaves to the user."""

    creates: str
    command: str


@dataclass(frozen=True)
class PackageRef:
    """A package by name, with a URL when it is not in any repository and weak_deps off to skip the extras it only recommends."""

    name: str
    url: Optional[str] = None
    weak_deps: bool = True


@dataclass(frozen=True)
class RepoDefinition:
    """A repository is either a .repo file to copy or a release package that brings it."""

    name: str
    file: Optional[str]
    dest: Optional[str]
    release_name: Optional[str]
    release_url: Optional[str]


@dataclass(frozen=True)
class AppDefinition:
    name: str
    packages: dict
    repos: dict
    source: Optional[SourceSpec]
    download: Optional[DownloadSpec]
    links: dict
    seeds: dict
    services: dict
    groups: tuple
    requires: tuple
    config: Optional[str]
    setup: Optional[SetupSpec] = None

    def method(self, distribution: str) -> Optional[InstallMethod]:
        """None means the app only has config to link and nothing to install."""
        if distribution in self.packages:
            return InstallMethod.PACKAGE
        if self.source:
            return InstallMethod.SOURCE
        if self.download:
            return InstallMethod.DOWNLOAD
        if self.packages:
            raise ConfigError(f"app '{self.name}' has no package for '{distribution}', no source and no download")
        return None


def load_app(paths: Paths, name: str, category: str = "app") -> AppDefinition:
    path = paths.catalog_for(category) / f"{name}.yml"
    where = f"catalog/{category}/{name}.yml"
    if not path.is_file():
        raise ConfigError(f"'{name}' is not in the catalog, expected {where}")

    data = load_mapping(path)
    check_keys(data, KEYS_APP, where)

    raw_packages = data.get("package") or {}
    if not isinstance(raw_packages, dict):
        raise ConfigError(f"{where}: 'package' must map a distribution to package names")
    packages = {
        distribution: _package_refs(items, f"{where}: package.{distribution}")
        for distribution, items in raw_packages.items()
    }

    raw_repos = data.get("repo") or {}
    if not isinstance(raw_repos, dict):
        raise ConfigError(f"{where}: 'repo' must map a distribution to repository names")
    repos = {
        distribution: text_list(names, f"{where}: repo.{distribution}")
        for distribution, names in raw_repos.items()
    }

    return AppDefinition(
        name=name,
        packages=packages,
        repos=repos,
        source=_load_source(data.get("source"), where),
        download=_load_download(data.get("download"), where),
        links=text_map(data.get("links"), f"{where}: links"),
        seeds=text_map(data.get("seeds"), f"{where}: seeds"),
        services=_load_services(data.get("services"), where),
        groups=text_list(data.get("groups"), f"{where}: groups"),
        requires=_load_requires(data.get("requires"), where),
        config=text(data, "config", where, required=False),
        setup=_load_setup(data.get("setup"), where),
    )


def _package_refs(raw: object, where: str) -> tuple:
    items = raw if isinstance(raw, list) else [raw]
    refs = []
    for item in items:
        if isinstance(item, str):
            refs.append(PackageRef(item))
        elif isinstance(item, dict):
            check_keys(item, KEYS_PACKAGE, where)
            weak_deps = item.get("weak_deps", True)
            if not isinstance(weak_deps, bool):
                raise ConfigError(f"{where}: weak_deps must be true or false")
            refs.append(PackageRef(text(item, "name", where), text(item, "url", where, required=False), weak_deps))
        else:
            raise ConfigError(f"{where}: each package must be a name or a mapping with name, and optionally url and weak_deps")
    return tuple(refs)


def _load_services(raw: object, where: str) -> dict:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: 'services' must be a mapping")
    check_keys(raw, KEYS_SERVICES, f"{where}: services")
    return {state: text_list(units, f"{where}: services.{state}") for state, units in raw.items()}


def load_repo(paths: Paths, name: str) -> RepoDefinition:
    path = paths.repos / f"{name}.yml"
    where = f"repo/{name}.yml"
    if not path.is_file():
        raise ConfigError(f"repository '{name}' is not in the catalog, expected {where}")

    data = load_mapping(path)
    check_keys(data, KEYS_REPO, where)
    release = data.get("release")
    if (release is None) == ("file" not in data):
        raise ConfigError(f"{where}: needs either 'file' or 'release'")

    if release is None:
        file = text(data, "file", where)
        if not (paths.repos / file).is_file():
            raise ConfigError(f"{where}: file '{file}' does not exist")
        return RepoDefinition(name, file, text(data, "dest", where, required=False) or f"{name}.repo", None, None)

    if not isinstance(release, dict):
        raise ConfigError(f"{where}: 'release' must be a mapping")
    check_keys(release, KEYS_RELEASE, f"{where}: release")
    return RepoDefinition(name, None, None, text(release, "name", where), text(release, "url", where))


def _load_setup(raw: object, where: str) -> Optional[SetupSpec]:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: 'setup' must be a mapping")
    where = f"{where}: setup"
    check_keys(raw, KEYS_SETUP, where)
    return SetupSpec(creates=text(raw, "creates", where), command=text(raw, "command", where))


def _load_requires(raw: object, where: str) -> tuple:
    requires = text_list(raw, f"{where}: requires")
    for item in requires:
        category, _, name = item.partition("/")
        if not category or not name:
            raise ConfigError(f"{where}: requires '{item}' must look like 'category/name'")
    return requires


def _load_download(raw: object, where: str) -> Optional[DownloadSpec]:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: 'download' must be a mapping")
    where = f"{where}: download"
    check_keys(raw, KEYS_DOWNLOAD, where)
    unpack = raw.get("unpack", False)
    if not isinstance(unpack, bool):
        raise ConfigError(f"{where}: unpack must be true or false")
    if unpack and raw.get("extract"):
        raise ConfigError(f"{where}: unpack and extract cannot be used together")
    if raw.get("bin") and not unpack:
        raise ConfigError(f"{where}: bin needs unpack")
    strip = raw.get("strip", 1)
    if isinstance(strip, bool) or not isinstance(strip, int) or strip < 0:
        raise ConfigError(f"{where}: strip must be a whole number, 0 or more")
    if "strip" in raw and not unpack:
        raise ConfigError(f"{where}: strip needs unpack")
    return DownloadSpec(
        url=text(raw, "url", where),
        version=text(raw, "version", where),
        dest=text(raw, "dest", where),
        mode=text(raw, "mode", where, required=False) or "755",
        extract=text(raw, "extract", where, required=False),
        unpack=unpack,
        bin=text_list(raw.get("bin"), f"{where}: bin"),
        strip=strip,
    )


def _load_source(raw: object, where: str) -> Optional[SourceSpec]:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: 'source' must be a mapping")
    where = f"{where}: source"
    check_keys(raw, KEYS_SOURCE, where)

    raw_depends = raw.get("depends") or {}
    if not isinstance(raw_depends, dict):
        raise ConfigError(f"{where}: 'depends' must map a distribution to package names")

    return SourceSpec(
        git=text(raw, "git", where),
        version=text(raw, "version", where),
        versions=text_map(raw.get("versions"), f"{where}: versions"),
        prefix=text(raw, "prefix", where),
        creates=text(raw, "creates", where),
        bin=text_list(raw.get("bin"), f"{where}: bin"),
        depends={d: text_list(n, f"{where}: depends.{d}") for d, n in raw_depends.items()},
        build=text_list(raw.get("build"), f"{where}: build"),
        install=text_list(raw.get("install"), f"{where}: install"),
    )


class Catalog:
    def __init__(self, paths: Paths):
        self._paths = paths
        self._apps: dict = {}
        self._repos: dict = {}

    def repo(self, name: str) -> RepoDefinition:
        if name not in self._repos:
            self._repos[name] = load_repo(self._paths, name)
        return self._repos[name]

    def get(self, name: str, category: str = "app") -> AppDefinition:
        if (category, name) not in self._apps:
            self._apps[(category, name)] = load_app(self._paths, name, category)
        return self._apps[(category, name)]

    def names(self, category: str = "app") -> list:
        return sorted(path.stem for path in self._paths.catalog_for(category).glob("*.yml"))
