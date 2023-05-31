import unittest
from unittest import mock
from pathlib import Path

from core import paths
from engine.config.catalog import load_app
from engine.config.host import discover_hosts
from engine.config.settings import remember, remembered_host
from engine.flow.executor import apply_plan
from engine.flow.plan import Plan
from engine.globals.errors import CommandError, ConfigError, PackagesFailed
from engine.globals.paths import Paths
from engine.resources.base import State
from engine.resources.command import CommandResource
from engine.resources.developer import DeveloperModeResource
from engine.resources.hostname import HostnameResource
from engine.resources.link import LinkResource
from engine.resources.package import PackageResource
from engine.resources.seed import SeedResource
from engine.system.manager import Winget, package_manager_for
from engine.system.platform import platform_for
from engine.system.shell import System
from helpers.support import FakeSystem, RepoTestCase

LIST = ("winget", "list", "--id", "Some.App", "--exact", "--accept-source-agreements")


class ElevatedSystem(FakeSystem):
    """Writes the results the elevated window would leave."""

    def __init__(self, codes: dict):
        super().__init__(platform="win")
        self._codes = codes

    def run(self, command, cwd=None, ok_codes=()) -> None:
        super().run(command, cwd, ok_codes)
        if command[0] == "powershell":
            results = command[-1].split("-LiteralPath ")[1].split(" -Value")[0].strip("'")
            Path(results).write_text("".join(f"{name} {code}\n" for name, code in self._codes.items()))


class WingetTest(unittest.TestCase):
    def test_windows_uses_winget(self):
        self.assertIsInstance(package_manager_for("windows", FakeSystem(platform="win")), Winget)

    def test_installed_follows_the_exit_code(self):
        self.assertTrue(Winget(FakeSystem(platform="win", answers={LIST: (0, "")})).is_installed("Some.App"))
        self.assertFalse(Winget(FakeSystem(platform="win")).is_installed("Some.App"))

    def test_several_packages_ask_for_permission_once_and_retry_what_failed(self):
        system = ElevatedSystem({"A.One": 0, "B.Two": 5})
        Winget(system).install(["A.One", "B.Two"])
        self.assertIn("-Verb RunAs", system.commands[0][-1])
        self.assertEqual([command[:4] for command in system.commands[1:]], [["winget", "install", "--id", "B.Two"]])

    def test_a_failed_package_does_not_stop_the_others(self):
        system = System(platform_for("win"))
        results = [mock.Mock(returncode=1), mock.Mock(returncode=0)]
        with mock.patch("subprocess.run", side_effect=results) as run:
            with mock.patch.object(Winget, "_install_elevated", return_value=["A.One", "B.Two"]):
                with self.assertRaises(PackagesFailed) as raised:
                    Winget(system).install(["A.One", "B.Two"])
        self.assertEqual(run.call_count, 2)
        self.assertEqual(raised.exception.failed, {"A.One": 1})

    def test_one_package_is_installed_by_its_exact_id(self):
        system = FakeSystem(platform="win")
        Winget(system).install(["A.One"])
        self.assertEqual([command[:5] for command in system.commands], [["winget", "install", "--id", "A.One", "--exact"]])

    def test_another_listed_name_also_counts_as_installed(self):
        named = ("winget", "list", "--name", "Other", "--exact", "--accept-source-agreements")
        winget = Winget(FakeSystem(platform="win", answers={named: (0, "")}))
        self.assertTrue(winget.is_installed("Some.App", "Other"))
        self.assertFalse(winget.is_installed("Some.App"))

    def test_a_finished_install_is_not_a_failure(self):
        for code in (0x8A150109, -1978334967):
            with mock.patch("subprocess.run", return_value=mock.Mock(returncode=code)):
                Winget(System(platform_for("win"))).install(["A.One"])
        with mock.patch("subprocess.run", return_value=mock.Mock(returncode=1)):
            with self.assertRaises(CommandError):
                Winget(System(platform_for("win"))).install(["A.One"])

    def test_weak_deps_off_is_an_error(self):
        with self.assertRaises(ConfigError):
            Winget(FakeSystem(platform="win")).install(["A.One"], weak_deps=False)


class StorePackageTest(unittest.TestCase):
    def test_a_store_package_is_installed_from_the_store(self):
        system = FakeSystem(platform="win")
        Winget(system).install(["msstore/SOMEID"])
        self.assertIn(("--id", "SOMEID", "--exact", "--source", "msstore"), [tuple(c[2:7]) for c in system.commands])


class WingetListingTest(unittest.TestCase):
    def test_the_whole_list_answers_without_asking_one_by_one(self):
        listing = ("winget", "list", "--accept-source-agreements")
        winget = Winget(FakeSystem(platform="win", answers={listing: (0, "Some App   Some.App   1.0   winget")}))
        self.assertTrue(winget.is_installed("Some.App"))
        self.assertFalse(winget.is_installed("Some.Ap"))


class UnlistedPackageTest(RepoTestCase):
    def test_a_package_the_system_does_not_list_counts_by_its_file(self):
        manager = Winget(FakeSystem(platform="win"))
        program = self.paths.home / "nasm.exe"
        resource = PackageResource("NASM.NASM", manager, creates=program)
        self.assertEqual(resource.check().state, State.NEW)
        self.write(program, "x")
        self.assertEqual(resource.check().state, State.OK)


class WindowsPlatformTest(unittest.TestCase):
    def test_elevating_quotes_the_arguments(self):
        script = platform_for("win").elevate(["reg", "add", "a key", "it's"])[-1]
        self.assertIn("-FilePath 'reg'", script)
        self.assertIn('add "a key" it\'\'s', script)
        self.assertIn("-Verb RunAs", script)

    def test_a_refused_prompt_is_a_failure(self):
        script = platform_for("win").elevate(["reg"])[-1]
        self.assertTrue(script.startswith("$ErrorActionPreference = 'Stop';"))

    def test_the_computer_is_renamed_with_administrator_rights(self):
        system = FakeSystem(platform="win")
        message = HostnameResource("a-long-computer-name", system).apply()
        self.assertIn("Rename-Computer -NewName", system.commands[0][-1])
        self.assertIn("a-long-computer-name", system.commands[0][-1])
        self.assertIn("-Verb RunAs", system.commands[0][-1])
        self.assertIn("restart Windows", message)

    def test_alacritty_links_into_app_data(self):
        app = load_app(Paths(root=paths.REPO), "alacritty", "app", "win")
        self.assertEqual(app.packages["windows"][0].name, "Alacritty.Alacritty")
        self.assertEqual(app.links["alacritty.win.toml"], "~/AppData/Roaming/alacritty/alacritty.toml")


    def test_the_tools_the_bootstrap_needs_are_declared_in_the_host(self):
        host = discover_hosts(Paths(root=paths.REPO))["iardo-desktop-game-win"]
        self.assertIn("git", [app.name for app in host.apps])
        self.assertIn("python3", host.dev)


class DeveloperModeTest(unittest.TestCase):
    def check(self, output: str) -> State:
        query = tuple(platform_for("win").developer_mode_query())
        return DeveloperModeResource(FakeSystem(platform="win", answers={query: (0, output)})).check().state

    def test_reads_the_registry_value(self):
        self.assertEqual(self.check("name REG_DWORD 0x1"), State.OK)
        self.assertEqual(self.check("name REG_DWORD 0x0"), State.NEW)
        self.assertEqual(self.check(""), State.NEW)

    def test_apply_asks_for_administrator_rights(self):
        system = FakeSystem(platform="win")
        DeveloperModeResource(system).apply()
        self.assertIn("-Verb RunAs", system.commands[0][-1])


class DryRunTest(RepoTestCase):
    def test_nothing_is_linked_or_copied(self):
        src = self.write(self.paths.config_app / "app" / "rc", "x")
        resources = [LinkResource(src, self.paths.home / "a" / "rc"), SeedResource(src, self.paths.home / "b" / "rc")]

        class Entry:
            def __init__(self, resource):
                self.resource = resource

        class Phase:
            name = "links"
            hooks: dict = {}

        class Planned:
            phase = Phase()
            entries = [Entry(resource) for resource in resources]

        system = FakeSystem(platform="win")
        system.dry_run = True
        lines = []
        apply_plan(Plan(phases=[Planned()]), system, out=lines.append)
        self.assertEqual(list(self.paths.home.iterdir()), [])
        self.assertEqual(len(lines), 2)


class CommandTest(RepoTestCase):
    def resource(self, path_value: str = "") -> CommandResource:
        system = FakeSystem(platform="win", answers={tuple(platform_for("win").path_query()): (0, path_value)})
        return CommandResource(self.paths.local_bin, self.paths.root / "main.py", system)

    def test_writes_the_launchers_and_adds_the_folder_to_the_path(self):
        resource = self.resource()
        self.assertEqual(resource.check().state, State.NEW)
        resource.apply()
        self.assertIn("main.py", (self.paths.local_bin / "dotfiles-sync.cmd").read_text())
        self.assertIn("main.py", (self.paths.local_bin / "dotfiles-sync").read_text())
        self.assertIn("ExpandString", resource.system.commands[0][-1])

    def test_nothing_to_do_when_the_folder_is_on_the_path(self):
        resource = self.resource(f"C:\\other;{self.paths.local_bin}")
        resource.apply()
        self.assertEqual(resource.check().state, State.OK)
        self.assertEqual(resource.system.commands, [])


class SettingsTest(RepoTestCase):
    def test_the_host_and_the_repo_are_remembered(self):
        remember(self.paths, "box-win")
        remember(self.paths)
        self.assertEqual(remembered_host(self.paths), "box-win")
        self.assertIn(f"repo = {self.paths.root.as_posix()}", self.paths.config_file.read_text())

    def test_the_old_host_file_moves_to_the_ini(self):
        self.write(self.paths.host_file_old, "box-gnu\n")
        self.assertEqual(remembered_host(self.paths), "box-gnu")
        remember(self.paths)
        self.assertFalse(self.paths.host_file_old.exists())
        self.assertEqual(remembered_host(self.paths), "box-gnu")


class SamplesTest(RepoTestCase):
    def test_hosts_in_docs_samples_are_found(self):
        manifest = "machine_name: a\nmachine_label: a\nplatform: win\ndistribution: windows\n"
        self.write(self.paths.samples / "@sample" / "manifest.yml", manifest)
        self.assertEqual(list(discover_hosts(self.paths)), ["@sample"])


if __name__ == "__main__":
    unittest.main()
