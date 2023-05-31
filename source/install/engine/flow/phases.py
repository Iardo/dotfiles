from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from engine.config.catalog import AppDefinition, InstallMethod
from engine.flow.context import Context
from engine.globals.errors import ConfigError
from engine.resources.download import DownloadResource, resolve_dest
from engine.resources.etc import EtcFileResource
from engine.resources.hostname import HostnameResource
from engine.resources.shell import LoginShellResource
from engine.resources.link import LinkResource
from engine.resources.npm import NpmResource
from engine.resources.package import PackageResource
from engine.resources.repo import ReleaseResource, RepoFileResource
from engine.resources.seed import SeedResource
from engine.resources.setup import SetupResource
from engine.resources.service import DISABLED, ENABLED, STARTED, GroupResource, ServiceResource
from engine.resources.source import SourceResource, resolve_prefix

LINK_EACH = "*"


@dataclass
class Phase:
    name: str
    resources: list = field(default_factory=list)
    hooks: dict = field(default_factory=dict)


@dataclass(frozen=True)
class AppChoice:
    app: AppDefinition
    version: Optional[str]
    category: str = "app"
    needed_by: Optional[str] = None


def _repos(context: Context, choices: list) -> Phase:
    names = []
    for choice in choices:
        names += [name for name in choice.app.repos.get(context.host.distribution, ()) if name not in names]

    resources = []
    for name in names:
        repo = context.catalog.repo(name)
        if repo.file:
            src = context.paths.repos / repo.file
            resources.append(RepoFileResource(src, context.paths.yum_repos / repo.dest, context.system))
        else:
            resources.append(ReleaseResource(repo.release_name, repo.release_url, context.manager))
    return Phase("repos", resources)


def _packages(context: Context, choices: list) -> Phase:
    refs = {}
    for choice in choices:
        if _method(context, choice) is not InstallMethod.PACKAGE:
            continue
        if choice.version:
            raise ConfigError(f"app '{choice.app.name}' comes from a package, it cannot have a version")
        for ref in choice.app.packages[context.host.distribution]:
            refs.setdefault(ref.name, ref)
    return Phase("packages", [PackageResource(ref.name, context.manager, ref.url, ref.weak_deps) for ref in refs.values()])


def _sources(context: Context, choices: list) -> Phase:
    resources = []
    for choice in choices:
        if _method(context, choice) is not InstallMethod.SOURCE:
            continue
        spec = choice.app.source
        version = choice.version or spec.version
        resources.append(
            SourceResource(choice.app.name, spec, version, context.host.distribution, context.paths, context.system, context.manager)
        )
    return Phase("sources", resources)


def _downloads(context: Context, choices: list) -> Phase:
    resources = [
        DownloadResource(choice.app.name, choice.app.download, context.paths, context.system)
        for choice in choices
        if _method(context, choice) is InstallMethod.DOWNLOAD
    ]
    return Phase("downloads", resources)


def _setup(context: Context, choices: list) -> Phase:
    resources = [
        SetupResource(app.name, app.setup, context.paths, context.system)
        for app, _ in _first_choice_per_app(choices)
        if app.setup
    ]
    return Phase("setup", resources)


def _npm(context: Context, choices: list) -> Phase:
    resources = [NpmResource(name, context.system, context.paths.home) for name in context.host.npm]
    return Phase("npm", resources)


def _machine(context: Context, choices: list) -> Phase:
    resources = [HostnameResource(context.host.machine_name, context.system)]
    if context.host.shell:
        resources.append(LoginShellResource(context.system.user(), context.host.shell, context.system))
    return Phase("machine", resources)


def _links(context: Context, choices: list) -> Phase:
    resources = []
    owner = {}
    for app, default_version in _first_choice_per_app(choices):
        pending = _config_links(context, app) + _bin_links(context, app, default_version)
        for link in pending:
            if link.dest in owner:
                raise ConfigError(f"'{link.dest}' is linked by both '{owner[link.dest]}' and '{app.name}'")
            owner[link.dest] = app.name
            resources.append(link)
    return Phase("links", resources)


def _seeds(context: Context, choices: list) -> Phase:
    resources = []
    for app, _ in _first_choice_per_app(choices):
        resources += [SeedResource(src, dest) for src, dest in _config_pairs(context, app, app.seeds)]
    return Phase("seeds", resources)


def _services(context: Context, choices: list) -> Phase:
    states = {"enable": ENABLED, "start": STARTED, "disable": DISABLED}
    resources = []
    for app, _ in _first_choice_per_app(choices):
        for key, units in app.services.items():
            resources += [ServiceResource(unit, states[key], context.system) for unit in units]
        resources += [GroupResource(context.system.user(), group, context.system) for group in app.groups]
    return Phase("services", resources)


def _etc(context: Context, choices: list) -> Phase:
    resources = []
    for entry in context.host.etc:
        resources += EtcFileResource.from_entry(entry, context.paths, context.system)
    return Phase("etc", resources, context.host.hooks)


def _method(context: Context, choice: AppChoice) -> Optional[InstallMethod]:
    return choice.app.method(context.host.distribution)


def _first_choice_per_app(choices: list) -> list:
    """The first version a host lists for an app is the one exposed in ~/.local/bin."""
    seen = {}
    for choice in choices:
        seen.setdefault(choice.app.name, choice)
    return [(choice.app, choice.version) for choice in seen.values()]


def _config_links(context: Context, app: AppDefinition) -> list:
    return [LinkResource(src, dest, context.backup) for src, dest in _config_pairs(context, app, app.links)]


def _config_pairs(context: Context, app: AppDefinition, mapping: dict) -> list:
    folder = context.paths.root / app.config if app.config else context.paths.config_app / app.name
    pairs = []
    for src_rel, dest_raw in mapping.items():
        dest = context.paths.expand_home(dest_raw)
        if not dest.is_absolute():
            raise ConfigError(f"app '{app.name}': link destination '{dest_raw}' must start with ~ or /")
        if src_rel == LINK_EACH:
            found = [(path, dest / path.name) for path in sorted(folder.iterdir()) if not path.name.startswith(".")]
        else:
            found = [(folder / src_rel, dest)]
        for src, target in found:
            if not src.exists():
                raise ConfigError(f"app '{app.name}': source '{src.relative_to(context.paths.root)}' does not exist")
            pairs.append((src, target))
    return pairs


def _bin_links(context: Context, app: AppDefinition, version: Optional[str]) -> list:
    method = app.method(context.host.distribution)
    if method is InstallMethod.DOWNLOAD:
        folder = resolve_dest(context.paths, app.download)
        return [LinkResource(folder / path, context.paths.local_bin / Path(path).name, context.backup) for path in app.download.bin]
    if method is not InstallMethod.SOURCE:
        return []
    prefix = resolve_prefix(context.paths, app.source, version or app.source.version)
    return [
        LinkResource(prefix / path, context.paths.local_bin / Path(path).name, context.backup)
        for path in app.source.bin
    ]


PHASE_BUILDERS: dict = {
    "repos": _repos,
    "packages": _packages,
    "sources": _sources,
    "downloads": _downloads,
    "setup": _setup,
    "links": _links,
    "seeds": _seeds,
    "npm": _npm,
    "etc": _etc,
    "services": _services,
    "machine": _machine,
}
PHASES_APP = ("repos", "packages", "sources", "downloads", "setup", "links", "seeds", "services")
