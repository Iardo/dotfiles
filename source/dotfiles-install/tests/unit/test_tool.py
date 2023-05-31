import hashlib
import io
import unittest
import zipfile
from dataclasses import replace

from helpers.support import FakeSystem, RepoTestCase

from engine.config.catalog import DownloadSpec
from engine.globals.errors import CommandError, ConfigError
from engine.resources.base import State
from engine.resources.installer import InstallerResource
from engine.resources.tool import ToolResource
from engine.system.platform import platform_for


def archive() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as file:
        file.writestr("tool-2/bin/tool.exe", "program")
    return buffer.getvalue()


# Built once, a zip stores the time and two builds can differ.
ARCHIVE = archive()


class DownloadingSystem(FakeSystem):
    def download(self, url, dest):
        dest.write_bytes(ARCHIVE)


class ToolTest(RepoTestCase):
    def resource(self, system, sha256=hashlib.sha256(ARCHIVE).hexdigest()):
        dest = self.paths.home / "Toolchain" / "tool" / "2"
        spec = DownloadSpec("https://x/t.zip", "2", f"{dest.parent}/{{version}}", "755", None, True, ("bin/tool.exe",), 1, sha256)
        return ToolResource("tool", spec, dest, system)

    def test_it_is_unpacked_and_put_on_the_path(self):
        system = DownloadingSystem(platform="win")
        tool = self.resource(system)
        self.assertEqual(tool.check().state, State.NEW)
        tool.apply()
        self.assertTrue((tool.dest / "bin" / "tool.exe").is_file())
        self.assertIn(str(tool.dest / "bin"), system.commands[-1][-1])

    def test_a_missing_shortcut_is_created(self):
        system = DownloadingSystem(platform="win")
        tool = self.resource(system)
        tool.spec = replace(tool.spec, shortcuts={"Tool": "bin/tool.exe"})
        tool.menu = self.paths.home / "menu"
        tool.apply()
        self.assertIn("Tool.lnk", system.commands[-1][-1])

    def test_program_files_is_written_by_the_administrator(self):
        system = DownloadingSystem(platform="win")
        tool = self.resource(system)
        tool.dest = self.paths.home / "Program Files" / "Tool" / "2"
        tool.spec = replace(tool.spec, writable=("config",))
        tool.apply()
        copy = system.commands[0][-1]
        self.assertIn("Copy-Item", copy)
        self.assertIn("icacls", copy)

    def test_a_wrong_sha256_installs_nothing(self):
        tool = self.resource(DownloadingSystem(platform="win"), sha256="0")
        with self.assertRaises(ConfigError):
            tool.apply()
        self.assertFalse(tool.dest.exists())

    def test_an_older_version_on_the_path_is_a_change(self):
        dest = self.paths.home / "Toolchain" / "tool" / "2"
        (dest / "bin").mkdir(parents=True)
        (dest / "bin" / "tool.exe").write_text("program")
        older = dest.parent / "1" / "bin"
        query = tuple(platform_for("win").path_query("Machine"))
        system = DownloadingSystem(platform="win", answers={query: (0, f"{older};{dest / 'bin'}")})
        self.assertEqual(self.resource(system).check().state, State.CHANGE)


class InstallerTest(RepoTestCase):
    def resource(self, system, creates):
        dest = self.paths.home / "Toolchain" / "driver" / "2" / "driver.msi"
        sha256 = hashlib.sha256(ARCHIVE).hexdigest()
        spec = DownloadSpec("https://x/driver.msi", "2", str(dest), "755", sha256=sha256, args=("/qn",), creates=str(creates))
        return InstallerResource("driver", spec, dest, system)

    def test_it_is_installed_when_the_file_it_creates_exists(self):
        creates = self.paths.home / "driver.sys"
        resource = self.resource(DownloadingSystem(platform="win"), creates)
        self.assertEqual(resource.check().state, State.NEW)
        creates.parent.mkdir(parents=True, exist_ok=True)
        creates.write_text("driver")
        self.assertEqual(resource.check().state, State.OK)

    def test_the_installer_is_removed_once_the_program_is_there(self):
        creates = self.write(self.paths.home / "driver.sys")
        resource = self.resource(DownloadingSystem(platform="win"), creates)
        self.write(resource.dest)
        self.assertEqual(resource.check().state, State.CHANGE)
        resource.apply()
        self.assertFalse(resource.dest.parent.parent.exists())
        self.assertEqual(resource.check().state, State.OK)

    def test_an_older_installed_version_is_a_change(self):
        query = ("driver-version",)
        for found, state in (("9.9", State.CHANGE), ("10.0", State.OK)):
            system = DownloadingSystem(platform="win", answers={query: (0, found)})
            spec = DownloadSpec("https://x/d.exe", "10.0", "d.exe", "755", sha256="0", args=("-s",), version_command=query)
            self.assertEqual(InstallerResource("driver", spec, self.paths.home / "d.exe", system).check().state, state)

    def test_an_error_counts_as_installed_only_when_it_is_there(self):
        creates = self.paths.home / "driver.sys"

        class FailingSystem(DownloadingSystem):
            installs = False

            def run_privileged(self, command, cwd=None, ok_codes=()):
                if self.installs:
                    creates.write_text("driver")
                raise CommandError("exited with 1")

        system = FailingSystem(platform="win")
        with self.assertRaises(CommandError):
            self.resource(system, creates).apply()
        system.installs = True
        self.assertIn("installed", self.resource(system, creates).apply())

    def test_the_msi_runs_elevated_and_silent(self):
        system = DownloadingSystem(platform="win")
        with self.assertRaises(ConfigError):
            self.resource(system, self.paths.home / "driver.sys").apply()
        command = system.commands[-1][-1]
        self.assertIn("msiexec", command)
        self.assertIn("RunAs", command)
        self.assertIn("/qn", command)


if __name__ == "__main__":
    unittest.main()
