"""Everything that changes from one operating system to another, the rest of the engine asks here."""

import os
import subprocess
import sys
from abc import ABC, abstractmethod
from typing import Optional, Sequence

from engine.globals.errors import ConfigError

# The keys of a catalog entry that every platform can honor.
KEYS_COMMON = frozenset({"package", "links", "seeds", "requires"})
KEY_FONTS = r"HKCU\Software\Microsoft\Windows NT\CurrentVersion\Fonts"
KEY_DEVELOPER_MODE = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock"
VALUE_DEVELOPER_MODE = "AllowDevelopmentWithoutDevLicense"


class Platform(ABC):
    """A platform is what a host names in `platform` and what a catalog entry has a block for."""

    name: str
    distributions: tuple
    catalog_keys: frozenset
    # What a host of this platform can ask for, among `etc`, `shell` and `firmware`.
    host_features: frozenset
    # What the user has to do for a new host name to count.
    hostname_note: str = "log in again so new windows keep opening"

    @abstractmethod
    def is_admin(self) -> bool: ...

    @abstractmethod
    def discard_input(self) -> None:
        """Drops what was typed before a question, so only what is typed after it answers."""

    @abstractmethod
    def elevate(self, command: Sequence[str]) -> list:
        """The command that runs with administrator rights, only asked when the user does not have them."""

    @abstractmethod
    def hostname_query(self) -> list: ...

    @abstractmethod
    def hostname_set(self, name: str) -> list: ...

    @abstractmethod
    def copy_system(self, src: str, dest: str, mode: str) -> list:
        """The command that copies a file the system owns."""

    @abstractmethod
    def shell_command(self, command: str) -> list:
        """A line written in the catalog, ready to run."""

    @abstractmethod
    def mode_command(self, mode: str, path: str) -> Optional[list]:
        """None means the platform has no file permissions to set."""


class Unix(Platform):
    def is_admin(self) -> bool:
        return os.geteuid() == 0

    def discard_input(self) -> None:
        import termios

        termios.tcflush(sys.stdin, termios.TCIFLUSH)

    def elevate(self, command: Sequence[str]) -> list:
        return ["sudo", *command]

    def shell_command(self, command: str) -> list:
        return ["sh", "-c", command]

    def mode_command(self, mode: str, path: str) -> Optional[list]:
        return ["chmod", mode, path]


class Gnu(Unix):
    name = "gnu"
    distributions = ("fedora",)
    catalog_keys = KEYS_COMMON | {"download", "groups", "merges", "repo", "services", "setup", "source"}
    host_features = frozenset({"etc", "firmware", "shell"})

    def hostname_query(self) -> list:
        return ["hostnamectl", "--static"]

    def hostname_set(self, name: str) -> list:
        return ["hostnamectl", "set-hostname", name]

    def copy_system(self, src: str, dest: str, mode: str) -> list:
        return ["install", "-D", "-m", mode, "-o", "root", "-g", "root", src, dest]


class Mac(Unix):
    name = "mac"
    distributions = ("macos",)
    catalog_keys = KEYS_COMMON | {"download", "setup", "source"}
    host_features = frozenset({"etc"})

    def hostname_query(self) -> list:
        return ["scutil", "--get", "LocalHostName"]

    def hostname_set(self, name: str) -> list:
        return ["scutil", "--set", "LocalHostName", name]

    def copy_system(self, src: str, dest: str, mode: str) -> list:
        # The BSD install has no -D, and the group of root is wheel.
        return ["install", "-m", mode, "-o", "root", "-g", "wheel", src, dest]


class Windows(Platform):
    """Packages, links and seeds work, what is not implemented raises an error."""

    name = "win"
    distributions = ("windows",)
    catalog_keys = KEYS_COMMON | {"download", "features", "fonts", "merges", "modules", "setup"}
    host_features = frozenset()
    hostname_note = "restart Windows to use it"

    def is_admin(self) -> bool:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())

    def discard_input(self) -> None:
        import msvcrt

        while msvcrt.kbhit():
            msvcrt.getwch()

    def elevate(self, command: Sequence[str]) -> list:
        """Windows asks for the rights in its own prompt, the output of the command stays in the elevated window."""
        program, *args = command
        options = f" -ArgumentList {self._quote(subprocess.list2cmdline(args))}" if args else ""
        # Without Stop a refused prompt is only a warning and the command looks done.
        script = f"$ErrorActionPreference = 'Stop'; $p = Start-Process -FilePath {self._quote(program)}{options} -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
        return ["powershell", "-NoProfile", "-Command", script]

    def hostname_query(self) -> list:
        return ["hostname"]

    def hostname_set(self, name: str) -> list:
        # Past 15 characters the NetBIOS name is cut, -Force accepts that without asking.
        return ["powershell", "-NoProfile", "-Command", f"Rename-Computer -NewName {self._quote(name)} -Force"]

    def copy_system(self, src: str, dest: str, mode: str) -> list:
        raise self._missing("copying system files")

    def shell_command(self, command: str) -> list:
        return ["powershell", "-NoProfile", "-Command", f"$ErrorActionPreference = 'Stop'; {command}"]

    def mode_command(self, mode: str, path: str) -> Optional[list]:
        return None

    def font_register(self, name: str, path: str) -> list:
        return ["reg", "add", KEY_FONTS, "/v", f"{name} (TrueType)", "/t", "REG_SZ", "/d", path, "/f"]

    def feature_query(self, name: str) -> list:
        script = f'(Get-CimInstance Win32_OptionalFeature -Filter "Name={self._quote(name)}").InstallState'
        return ["powershell", "-NoProfile", "-Command", script]

    def feature_enable(self, names: Sequence[str]) -> list:
        features = ",".join(self._quote(name) for name in names)
        script = f"$ErrorActionPreference = 'Stop'; Enable-WindowsOptionalFeature -Online -All -NoRestart -FeatureName {features}"
        return ["powershell", "-NoProfile", "-Command", script]

    def extract_msi(self, archive: str, folder: str) -> list:
        # An administrative install only writes the files to the folder, nothing is registered.
        return ["msiexec", "/a", archive, "/qn", f"TARGETDIR={folder}"]

    def extract_7z(self, archive: str, folder: str) -> list:
        # The tar of Windows reads 7z, the one of Git Bash does not, so it is called by its path.
        return [os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tar.exe"), "-xf", archive, "-C", folder]

    def shortcut_query(self, link: str) -> list:
        script = f"(New-Object -ComObject WScript.Shell).CreateShortcut({self._quote(link)}).TargetPath"
        return ["powershell", "-NoProfile", "-Command", script]

    def shortcut_create(self, link: str, target: str) -> list:
        script = (
            f"$ErrorActionPreference = 'Stop'; $s = (New-Object -ComObject WScript.Shell).CreateShortcut({self._quote(link)}); "
            f"$s.TargetPath = {self._quote(target)}; $s.WorkingDirectory = {self._quote(os.path.dirname(target))}; $s.Save()"
        )
        return ["powershell", "-NoProfile", "-Command", script]

    def tree_copy(self, src: str, dest: str, writable: list) -> list:
        """A copy takes the permissions of the folder it lands in, a move would keep those of the temporary one."""
        script = (
            f"$ErrorActionPreference = 'Stop'; New-Item -ItemType Directory -Force -Path {self._quote(os.path.dirname(dest))} | Out-Null; "
            f"Copy-Item -LiteralPath {self._quote(src)} -Destination {self._quote(dest)} -Recurse"
        )
        for folder in writable:
            # S-1-5-32-545 is the Users group, whatever the language of Windows calls it.
            script += (
                f"; New-Item -ItemType Directory -Force -Path {self._quote(folder)} | Out-Null; "
                f"icacls {self._quote(folder)} /grant '*S-1-5-32-545:(OI)(CI)M' | Out-Null; if ($LASTEXITCODE) {{ exit $LASTEXITCODE }}"
            )
        return ["powershell", "-NoProfile", "-Command", script]

    def developer_mode_query(self) -> list:
        return ["reg", "query", KEY_DEVELOPER_MODE, "/v", VALUE_DEVELOPER_MODE]

    def developer_mode_enable(self) -> list:
        return ["reg", "add", KEY_DEVELOPER_MODE, "/v", VALUE_DEVELOPER_MODE, "/t", "REG_DWORD", "/d", "1", "/f"]

    def path_query(self, scope: str = "User") -> list:
        return ["powershell", "-NoProfile", "-Command", f"[Environment]::GetEnvironmentVariable('Path', '{scope}')"]

    def path_remove(self, folders: Sequence[str], scope: str) -> list:
        key = "HKCU:\\Environment" if scope == "User" else "HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment"
        removed = ",".join(self._quote(folder) for folder in folders)
        script = (
            f"$ErrorActionPreference = 'Stop'; $old = (Get-Item '{key}').GetValue('Path', '', 'DoNotExpandEnvironmentNames'); "
            f"$new = @($old -split ';' | Where-Object {{ $_ -and @({removed}) -notcontains $_ }}) -join ';'; "
            f"Set-ItemProperty '{key}' Path $new -Type ExpandString"
        )
        return ["powershell", "-NoProfile", "-Command", script]

    def path_add(self, folder: str) -> list:
        """The registry is edited as it is stored, so the variables written in other entries are kept."""
        script = (
            "$old = (Get-Item 'HKCU:\\Environment').GetValue('Path', '', 'DoNotExpandEnvironmentNames'); "
            f"$new = @($old.TrimEnd(';'), {self._quote(folder)}) -ne '' -join ';'; "
            "Set-ItemProperty 'HKCU:\\Environment' Path $new -Type ExpandString"
        )
        return ["powershell", "-NoProfile", "-Command", script]

    def _quote(self, value: str) -> str:
        escaped = value.replace("'", "''")
        return f"'{escaped}'"

    def _missing(self, what: str) -> ConfigError:
        return ConfigError(f"{what} is not implemented on Windows yet")


PLATFORMS = {platform.name: platform for platform in (Gnu(), Mac(), Windows())}


def platform_for(name: str) -> Platform:
    if name not in PLATFORMS:
        raise ConfigError(f"platform '{name}' is not one of {list(PLATFORMS)}")
    return PLATFORMS[name]
