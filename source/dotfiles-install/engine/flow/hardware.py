from engine.flow.context import Context
from engine.globals.errors import ConfigError
from engine.flow.unlisted import declared_packages

SUFFIXES = ("", ".xz", ".zst")


def firmware_files(context: Context) -> list:
    """Every firmware file on disk that a loaded driver can ask for."""
    _, listing = context.system.query(["lsmod"])
    modules = [line.split()[0] for line in listing.splitlines()[1:] if line.strip()]

    patterns = set()
    for module in modules:
        _, output = context.system.query(["modinfo", "-F", "firmware", module])
        patterns.update(output.split())

    base = context.paths.system_firmware
    found = set()
    for pattern in patterns:
        for suffix in SUFFIXES:
            found.update(str(path) for path in base.glob(pattern + suffix))
    return sorted(found)


def find_undeclared_firmware(context: Context) -> list:
    """Packages with firmware the loaded drivers can use that the host does not declare."""
    if "firmware" not in context.system.platform.host_features:
        raise ConfigError(f"the firmware check does not work on platform '{context.host.platform}'")
    owners = context.manager.owners(firmware_files(context))
    declared = declared_packages(context)
    return sorted((name for name in owners if name not in declared), key=str.lower)
