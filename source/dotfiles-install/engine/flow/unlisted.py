"""What is on the machine and nothing in the host declares, it is only reported, never removed."""

import json
import re
from fnmatch import fnmatch
from pathlib import Path

from engine.flow.context import Context
from engine.flow.plan import build_plan
from engine.globals.errors import ConfigError
from engine.resources.extension import CodeEditor, vsix_identity

CATEGORIES = ("app", "dev", "hw", "sys")
FOLDER_TOOLS = Path("C:/Toolchain")
# What comes with Node itself.
NPM_BUNDLED = {"corepack", "npm"}


def declared_packages(context: Context) -> set:
    plan = build_plan(context, ["repos", "packages"])
    return {getattr(entry.resource, "name", None) for entry in plan.entries()}


def find_unlisted(context: Context) -> list:
    if context.host.platform == "win":
        found = _packages_windows(context) + _tools(context) + _npm(context) + _extensions(context) + _path_folders(context)
    else:
        found = list(set(context.manager.user_installed()) - declared_packages(context))
    kept = [name for name in found if not any(fnmatch(name, pattern) for pattern in context.host.ignore)]
    return sorted(kept, key=str.lower)


def _declared_apps(context: Context) -> list:
    """Every entry the host asks for, with what those require."""
    names = [("app", ref.name) for ref in context.host.apps] + context.host.named()
    apps = {}
    while names:
        category, name = names.pop()
        if (category, name) in apps:
            continue
        apps[(category, name)] = context.catalog.get(name, category)
        names += [tuple(item.split("/", 1)) for item in apps[(category, name)].requires]
    return list(apps.values())


def _packages_windows(context: Context) -> list:
    """winget does not know what the user chose, so only what the catalog knows and the host left out is reported."""
    declared = declared_packages(context)
    known = set()
    for category in CATEGORIES:
        for name in context.catalog.names(category):
            try:
                app = context.catalog.get(name, category)
            except ConfigError:
                continue
            known |= {ref.name for ref in app.packages.get(context.host.distribution, ())}
    return [f"winget   {name}" for name in known - declared if context.manager.listed(name)]


def _tools(context: Context) -> list:
    """Version folders of the tools folder that no entry of the host writes, like the one of an older version."""
    declared = set()
    for app in _declared_apps(context):
        if app.download:
            dest = app.download.dest.replace("{version}", app.download.version)
            declared.add("/".join(Path(dest).parts[1:4]).lower())
        if app.setup:
            found = re.findall(r"C:[/\\]Toolchain[/\\][\w.-]+[/\\][\w.-]+", app.setup.command)
            declared |= {"/".join(Path(path).parts[1:4]).lower() for path in found}
    folders = [folder for folder in FOLDER_TOOLS.glob("*/*") if folder.is_dir()]
    return [f"folder   {folder.as_posix()}" for folder in folders if "/".join(folder.parts[1:4]).lower() not in declared]


def _npm(context: Context) -> list:
    code, output = context.system.query(["npm", "ls", "--global", "--depth=0", "--json"])
    if code != 0:
        return []
    installed = json.loads(output).get("dependencies", {})
    return [f"npm      {name}" for name in set(installed) - set(context.host.npm) - NPM_BUNDLED]


def _extensions(context: Context) -> list:
    declared = set()
    for app in _declared_apps(context):
        for item in app.extensions:
            if not item.endswith(".vsix"):
                declared.add(item.lower().partition("@")[0])
                continue
            path = context.paths.expand_home(item)
            if not path.is_file():
                # Its id is inside the file, without it nothing can be told apart.
                return []
            declared.add(vsix_identity(path)[0])
    installed = CodeEditor(context.system, context.paths.home).installed()
    return [f"vscode   {name}" for name in set(installed) - declared]


def _path_folders(context: Context) -> list:
    _, output = context.system.query(context.system.platform.path_query("User"))
    return [f"PATH     {entry} (does not exist)" for entry in output.strip().split(";") if entry and not Path(entry).exists()]
