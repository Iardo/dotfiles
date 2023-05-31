class EngineError(Exception):
    """A failure the user can fix by editing the repo or the system."""


class ConfigError(EngineError):
    """A host manifest or catalog entry is invalid."""


class CommandError(EngineError):
    """An external command exited with an error."""
