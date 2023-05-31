from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from core import paths
from engine.config.catalog import AppDefinition, InstallMethod
from engine.config.render import tokens
from engine.flow.context import Context
from engine.globals.errors import ConfigError
from engine.resources.activation import ActivationResource
from engine.resources.command import CommandResource
from engine.resources.developer import DeveloperModeResource
from engine.resources.download import DownloadResource, resolve_dest
from engine.resources.etc import EtcFileResource
from engine.resources.extension import SUFFIX_VSIX, CodeEditor, ExtensionResource
from engine.resources.feature import FeatureResource
from engine.resources.font import FontResource
from engine.resources.hostname import HostnameResource
from engine.resources.shell import LoginShellResource
from engine.resources.link import LinkResource
from engine.resources.merge import MergeResource
from engine.resources.module import ModuleResource
from engine.resources.npm import NpmResource
from engine.resources.installer import InstallerResource
from engine.resources.package import PackageResource
from engine.resources.path_length import PathLengthResource
from engine.resources.portable import PortablePathResource
from engine.resources.repo import ReleaseResource, RepoFileResource
from engine.resources.seed import SeedResource
from engine.resources.setup import SetupResource
from engine.resources.service import DISABLED, ENABLED, STARTED, GroupResource, ServiceResource
from engine.resources.source import SourceResource, resolve_prefix
from engine.resources.tool import ToolResource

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
    resources = []
    for ref in refs.values():
        creates = context.paths.expand_home(ref.creates) if ref.creates else None
        resources.append(PackageResource(ref.name, context.manager, ref.url, ref.weak_deps, ref.listed_as, creates, ref.override, ref.close, ref.fallback))
    return Phase("packages", resources)


def _features(context: Context, choices: list) -> Phase:
    names = []
    for app, _ in _first_choice_per_app(choices):
        names += [name for name in app.features if name not in names]
    return Phase("features", [FeatureResource(name, context.system) for name in names])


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
    resources = []
    for choice in choices:
        if _method(context, choice) is not InstallMethod.DOWNLOAD:
            continue
        spec = choice.app.download
        if context.host.platform == "win":
            dest = resolve_dest(context.paths, spec)
            if spec.args:
                resources.append(InstallerResource(choice.app.name, spec, dest, context.system))
            else:
                menu = context.paths.home / "AppData/Roaming/Microsoft/Windows/Start Menu/Programs"
                resources.append(ToolResource(choice.app.name, spec, dest, context.system, menu))
        else:
            resources.append(DownloadResource(choice.app.name, spec, context.paths, context.system))
    return Phase("downloads", resources)


def _setups(context: Context, choices: list, early: bool) -> list:
    return [
        SetupResource(app.name, app.setup, context.paths, context.system)
        for app in _required_first([app for app, _ in _first_choice_per_app(choices)])
        if app.setup and app.setup.early is early
    ]


def _required_first(apps: list) -> list:
    """The same apps, each one after what it requires, so a setup finds what it needs already set up."""
    by_name = {app.name: app for app in apps}
    ordered, seen = [], set()

    def visit(app: AppDefinition):
        if app.name in seen:
            return
        seen.add(app.name)
        for requirement in app.requires:
            needed = by_name.get(requirement.partition("/")[2])
            if needed:
                visit(needed)
        ordered.append(app)

    for app in apps:
        visit(app)
    return ordered


def _prepare(context: Context, choices: list) -> Phase:
    return Phase("prepare", _setups(context, choices, early=True))


def _setup(context: Context, choices: list) -> Phase:
    return Phase("setup", _setups(context, choices, early=False))


def _portables(context: Context, choices: list) -> Phase:
    needed = context.host.platform == "win" and any(_method(context, choice) is InstallMethod.PACKAGE for choice in choices)
    winget = context.paths.home / "AppData" / "Local" / "Microsoft" / "WinGet"
    return Phase("portables", [PortablePathResource(winget, context.system)] if needed else [])


def _extensions(context: Context, choices: list) -> Phase:
    editor = CodeEditor(context.system, context.paths.home)
    resources = [
        ExtensionResource(name, context.paths.expand_home(name) if name.endswith(SUFFIX_VSIX) else None, editor)
        for app, _ in _first_choice_per_app(choices)
        for name in app.extensions
    ]
    return Phase("extensions", resources)


def _modules(context: Context, choices: list) -> Phase:
    folder = context.paths.home / "Documents" / "PowerShell" / "Modules"
    resources = [
        ModuleResource(name, version, folder, context.system)
        for app, _ in _first_choice_per_app(choices)
        for name, version in app.modules.items()
    ]
    return Phase("modules", resources)


def _fonts(context: Context, choices: list) -> Phase:
    folder = context.paths.home / "AppData" / "Local" / "Microsoft" / "Windows" / "Fonts"
    resources = []
    for app, _ in _first_choice_per_app(choices):
        source = context.paths.root / app.config if app.config else context.paths.config_app / app.name
        for pattern in app.fonts:
            found = sorted(source.glob(pattern))
            if not found:
                raise ConfigError(f"app '{app.name}': no font matches '{pattern}'")
            resources += [FontResource(src, folder, context.system) for src in found]
    return Phase("fonts", resources)


def _npm(context: Context, choices: list) -> Phase:
    resources = [NpmResource(name, context.system, context.paths.home) for name in context.host.npm]
    return Phase("npm", resources)


def _machine(context: Context, choices: list) -> Phase:
    resources = [HostnameResource(context.host.machine_name, context.system)]
    if context.host.shell:
        resources.append(LoginShellResource(context.system.user(), context.host.shell, context.system))
    if context.host.platform == "win":
        resources.append(ActivationResource(context.system))
    return Phase("machine", resources)


def _path(context: Context, choices: list) -> Phase:
    needed = context.host.platform == "win"
    return Phase("path", [PathLengthResource(context.system)] if needed else [])


def _developer(context: Context, choices: list) -> Phase:
    needed = context.host.platform == "win" and any(app.links for app, _ in _first_choice_per_app(choices))
    return Phase("developer", [DeveloperModeResource(context.system)] if needed else [])


def _command(context: Context, choices: list) -> Phase:
    if context.host.platform != "win":
        return Phase("command", [])
    script = paths.module(context.paths.root, "install") / "main.py"
    return Phase("command", [CommandResource(context.paths.local_bin, script, context.system)])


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


def _merges(context: Context, choices: list) -> Phase:
    resources = []
    for app, _ in _first_choice_per_app(choices):
        for dest, sources in app.merges.items():
            (shared, target), (override, _) = [_config_pairs(context, app, {source: dest})[0] for source in sources]
            resources.append(MergeResource(shared, override, target, context.backup, tokens(context.paths)))
    return Phase("merges", resources)


def _seeds(context: Context, choices: list) -> Phase:
    resources = []
    for app, _ in _first_choice_per_app(choices):
        resources += [SeedResource(src, dest, tokens(context.paths)) for src, dest in _config_pairs(context, app, app.seeds)]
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
        if context.host.platform == "win":
            return []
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
    "developer": _developer,
    "prepare": _prepare,
    "packages": _packages,
    "portables": _portables,
    "features": _features,
    "sources": _sources,
    "downloads": _downloads,
    "setup": _setup,
    "extensions": _extensions,
    "modules": _modules,
    "command": _command,
    "links": _links,
    "merges": _merges,
    "seeds": _seeds,
    "fonts": _fonts,
    "npm": _npm,
    "etc": _etc,
    "services": _services,
    "machine": _machine,
    "path": _path,
}
PHASES_APP = ("repos", "developer", "prepare", "packages", "portables", "features", "sources", "downloads", "setup", "extensions", "modules", "links", "merges", "seeds", "fonts", "services", "path")
