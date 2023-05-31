from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from engine.globals.errors import ConfigError
from engine.globals.paths import Paths
from engine.config.schema import check_keys, load_mapping, text, text_list, text_map
from engine.system.platform import PLATFORMS, platform_for

# What can sit next to the platform blocks, `config` is the folder of the files and the rest is shared by all of them.
KEYS_SHARED = {"config", "links", "requires", "seeds"}
KEYS_DOWNLOAD = {"url", "version", "dest", "mode", "extract", "strip", "unpack", "bin", "sha256", "args", "creates", "version_command", "shortcuts", "writable"}
KEYS_FALLBACK = {"args", "publisher", "url"}
KEYS_PACKAGE = {"close", "creates", "fallback", "listed_as", "name", "override", "url", "weak_deps"}
KEYS_SERVICES = {"enable", "start", "disable"}
KEYS_SETUP = {"admin", "creates", "command", "description", "early", "unless"}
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
    sha256: Optional[str] = None
    # A Windows installer, the silent options it runs with and how to know it already ran,
    # by the file it leaves behind or by a command that prints the installed version.
    args: tuple = ()
    creates: Optional[str] = None
    version_command: tuple = ()
    # Start menu names and the program of the unpacked folder each one opens, only on Windows.
    shortcuts: dict = field(default_factory=dict)
    # Folders of a tool in Program Files that the program writes into, '.' is the whole tool.
    writable: tuple = ()


@dataclass(frozen=True)
class SetupSpec:
    """A command for what a package leaves to the user, done when the file it creates exists or when unless succeeds."""

    creates: Optional[str]
    command: str
    unless: Optional[str] = None
    admin: bool = False
    description: Optional[str] = None
    # It runs before the packages, for what changes where their installers write.
    early: bool = False


@dataclass(frozen=True)
class FallbackSpec:
    """The installer of who makes a package, for when the repository cannot install it."""

    url: str
    publisher: str
    args: tuple


@dataclass(frozen=True)
class PackageRef:
    """A package by name, with a URL when it is not in any repository and weak_deps off to skip the extras it only recommends, listed_as when winget shows it under another name, creates when the system does not list it at all, override for the options of its installer and close for the process of an app the installer starts, fallback for the installer of its maker."""

    name: str
    url: Optional[str] = None
    weak_deps: bool = True
    listed_as: Optional[str] = None
    creates: Optional[str] = None
    override: Optional[str] = None
    close: Optional[str] = None
    fallback: Optional[FallbackSpec] = None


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
    # Windows feature names.
    features: tuple = ()
    # File patterns inside the config folder of the app.
    fonts: tuple = ()
    # PowerShell module names and their versions.
    modules: dict = field(default_factory=dict)
    # A generated file and its two sources, the shared one and the one of the system.
    merges: dict = field(default_factory=dict)
    # Ids of VS Code extensions, `id@version` to pin one, or paths of .vsix files.
    extensions: tuple = ()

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


def load_app(paths: Paths, name: str, category: str, platform: str) -> AppDefinition:
    """The entry as one platform sees it, its block merged with what every platform shares."""
    path = paths.catalog_for(category) / f"{name}.yml"
    where = f"catalog/{category}/{name}.yml"
    if not path.is_file():
        raise ConfigError(f"'{name}' is not in the catalog, expected {where}")

    data = _select_platform(load_mapping(path), platform, name, where)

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

    download = _load_download(data.get("download"), where)
    if platform != "win" and download and (download.args or download.creates or download.version_command):
        raise ConfigError(f"{where}: download args, creates and version_command are only for Windows")
    if platform != "win" and download and download.shortcuts:
        raise ConfigError(f"{where}: download shortcuts are only for Windows")
    if platform == "win" and download:
        if not download.sha256 or "{version}" not in download.dest or download.extract:
            raise ConfigError(f"{where}: a Windows download needs sha256 and {{version}} in dest, and has no extract")
        if download.unpack and not download.bin:
            raise ConfigError(f"{where}: an unpacked Windows download needs bin")
        if not set(download.shortcuts.values()) <= set(download.bin):
            raise ConfigError(f"{where}: every shortcut must open a program listed in bin")
        probes = bool(download.creates) + bool(download.version_command)
        if probes != bool(download.args) or (download.args and download.unpack):
            raise ConfigError(f"{where}: a Windows installer needs args and one of creates or version_command, and is not unpacked")

    return AppDefinition(
        name=name,
        packages=packages,
        repos=repos,
        source=_load_source(data.get("source"), where),
        download=download,
        links=text_map(data.get("links"), f"{where}: links"),
        seeds=text_map(data.get("seeds"), f"{where}: seeds"),
        services=_load_services(data.get("services"), where),
        groups=text_list(data.get("groups"), f"{where}: groups"),
        requires=_load_requires(data.get("requires"), where),
        config=text(data, "config", where, required=False),
        setup=_load_setup(data.get("setup"), where),
        features=text_list(data.get("features"), f"{where}: features"),
        fonts=text_list(data.get("fonts"), f"{where}: fonts"),
        modules=text_map(data.get("modules"), f"{where}: modules"),
        merges=_load_merges(data.get("merges"), where),
        extensions=text_list(data.get("extensions"), f"{where}: extensions"),
    )


def _select_platform(raw: dict, platform: str, name: str, where: str) -> dict:
    """Every block is checked, so a mistake for another platform shows up on this one."""
    check_keys(raw, KEYS_SHARED | set(PLATFORMS), where)
    for other in PLATFORMS:
        if other not in raw:
            continue
        block = raw[other]
        if not isinstance(block, dict):
            raise ConfigError(f"{where}: '{other}' must be a mapping, write {{}} when it only needs what is shared")
        rules = platform_for(other)
        check_keys(block, set(rules.catalog_keys), f"{where}: {other}")
        for key in ("package", "repo"):
            if isinstance(block.get(key), dict):
                check_keys(block[key], set(rules.distributions), f"{where}: {other}.{key}")

    if platform not in raw:
        raise ConfigError(f"{where}: has no '{platform}' block, '{name}' is not supported there")

    block = raw[platform]
    data = {**raw, **block}
    for key in ("links", "seeds"):
        maps = [raw.get(key), block.get(key)]
        data[key] = {**text_map(maps[0], f"{where}: {key}"), **text_map(maps[1], f"{where}: {platform}.{key}")}
    shared = text_list(raw.get("requires"), f"{where}: requires")
    data["requires"] = [*shared, *text_list(block.get("requires"), f"{where}: {platform}.requires")]
    return {key: value for key, value in data.items() if key not in PLATFORMS}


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
            url = text(item, "url", where, required=False)
            listed_as = text(item, "listed_as", where, required=False)
            creates = text(item, "creates", where, required=False)
            override = text(item, "override", where, required=False)
            close = text(item, "close", where, required=False)
            fallback = _load_fallback(item.get("fallback"), where)
            refs.append(PackageRef(text(item, "name", where), url, weak_deps, listed_as, creates, override, close, fallback))
        else:
            raise ConfigError(f"{where}: each package must be a name or a mapping with name, and optionally close, creates, fallback, listed_as, override, url and weak_deps")
    return tuple(refs)


def _load_fallback(raw: object, where: str) -> Optional[FallbackSpec]:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: 'fallback' must be a mapping")
    where = f"{where}: fallback"
    check_keys(raw, KEYS_FALLBACK, where)
    url = text(raw, "url", where)
    if not url.startswith("https://"):
        raise ConfigError(f"{where}: url must use https")
    return FallbackSpec(url, text(raw, "publisher", where), tuple(text_list(raw.get("args", []), f"{where}: args")))


def _load_merges(raw: object, where: str) -> dict:
    merges = raw or {}
    if not isinstance(merges, dict):
        raise ConfigError(f"{where}: 'merges' must map a destination to its two source files")
    for dest, sources in merges.items():
        if not isinstance(sources, list) or len(sources) != 2 or len(set(sources)) != 2:
            raise ConfigError(f"{where}: merges '{dest}' needs the shared file and the one of the system")
    return {dest: tuple(sources) for dest, sources in merges.items()}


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
    creates = text(raw, "creates", where, required=False)
    unless = text(raw, "unless", where, required=False)
    if bool(creates) == bool(unless):
        raise ConfigError(f"{where}: needs either 'creates' or 'unless'")
    # The plan shows it, a command says little and can be very long.
    description = text(raw, "description", where, required=bool(unless))
    admin = raw.get("admin", False)
    if not isinstance(admin, bool):
        raise ConfigError(f"{where}: admin must be true or false")
    early = raw.get("early", False)
    if not isinstance(early, bool):
        raise ConfigError(f"{where}: early must be true or false")
    return SetupSpec(creates=creates, command=text(raw, "command", where), unless=unless, admin=admin, description=description, early=early)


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
        sha256=text(raw, "sha256", where, required=False),
        args=text_list(raw.get("args"), f"{where}: args"),
        creates=text(raw, "creates", where, required=False),
        version_command=text_list(raw.get("version_command"), f"{where}: version_command"),
        shortcuts=text_map(raw.get("shortcuts"), f"{where}: shortcuts"),
        writable=text_list(raw.get("writable"), f"{where}: writable"),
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
    def __init__(self, paths: Paths, platform: str):
        self._paths = paths
        self._platform = platform
        self._apps: dict = {}
        self._repos: dict = {}

    def repo(self, name: str) -> RepoDefinition:
        if name not in self._repos:
            self._repos[name] = load_repo(self._paths, name)
        return self._repos[name]

    def get(self, name: str, category: str = "app") -> AppDefinition:
        if (category, name) not in self._apps:
            self._apps[(category, name)] = load_app(self._paths, name, category, self._platform)
        return self._apps[(category, name)]

    def names(self, category: str = "app") -> list:
        return sorted(path.stem for path in self._paths.catalog_for(category).glob("*.yml"))
