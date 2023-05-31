class EngineError(Exception):
    """A failure the user can fix by editing the repo or the system."""


class ConfigError(EngineError):
    """A host manifest or catalog entry is invalid."""


class CommandError(EngineError):
    """An external command exited with an error."""

    def __init__(self, message: str, code: int = 1):
        super().__init__(message)
        self.code = code


class PackagesFailed(CommandError):
    """Some packages did not install, the others did."""

    def __init__(self, failed: dict):
        super().__init__(", ".join(f"{name} (exit 0x{code:08X})" for name, code in failed.items()))
        self.failed = failed
