import os
import unittest
from pathlib import Path
from types import SimpleNamespace

from engine.config.catalog import SourceSpec
from engine.config.host import EtcEntry
from engine.flow.phases import _required_first
from engine.config.catalog import DownloadSpec, SetupSpec
from engine.resources.base import State
from engine.globals.errors import ConfigError
from engine.system.manager import BREW, Brew
from engine.resources.download import DownloadResource
from engine.resources.extension import ExtensionResource
from engine.resources.setup import SetupResource
from engine.resources.hostname import HostnameResource
from engine.resources.npm import NpmResource
from engine.resources.etc import EtcFileResource
from engine.resources.link import LinkResource
from engine.resources.repo import ReleaseResource
from engine.resources.seed import SeedResource
from engine.resources.shell import LoginShellResource
from engine.resources.service import DISABLED, ENABLED, STARTED, GroupResource, ServiceResource
from engine.resources.package import PackageResource
from engine.resources.source import SourceResource

from helpers.support import FakeManager, FakeSystem, RepoTestCase


class LinkTest(RepoTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.src = self.write(self.paths.config_app / "app" / "rc", "x")
        self.dest = self.paths.home / ".config" / "app" / "rc"

    def link(self, backup: bool = False) -> LinkResource:
        return LinkResource(self.src, self.dest, backup)

    def test_new_then_ok_after_apply(self):
        self.assertIs(self.link().check().state, State.NEW)
        self.link().apply()
        self.assertTrue(self.dest.is_symlink())
        self.assertIs(self.link().check().state, State.OK)

    def test_symlink_to_elsewhere_is_repaired(self):
        self.dest.parent.mkdir(parents=True)
        self.dest.symlink_to("/dev/null")
        self.assertIs(self.link().check().state, State.CHANGE)
        self.link().apply()
        self.assertIs(self.link().check().state, State.OK)

    def test_real_file_is_a_conflict_and_only_pending_with_backup(self):
        self.write(self.dest, "mine")
        check = self.link().check()
        self.assertIs(check.state, State.CONFLICT)
        self.assertFalse(self.link().pending(check))
        self.assertTrue(self.link(backup=True).pending(check))

    def test_backup_keeps_the_old_file(self):
        self.write(self.dest, "mine")
        self.link(backup=True).apply()
        saved = list(self.dest.parent.glob("rc.bak-*"))
        self.assertEqual([path.read_text() for path in saved], ["mine"])
        self.assertIs(self.link().check().state, State.OK)


class DownloadTest(RepoTestCase):
    SPEC = DownloadSpec(url="https://x/tool-{version}.phar", version="2.0", dest="~/.local/bin/tool", mode="755")

    def test_state_follows_the_file(self):
        resource = DownloadResource("tool", self.SPEC, self.paths, FakeSystem())
        self.assertIs(resource.check().state, State.NEW)
        self.write(self.paths.home / ".local" / "bin" / "tool")
        self.assertIs(resource.check().state, State.OK)

    def test_apply_fetches_the_versioned_url_and_sets_the_mode(self):
        system = FakeSystem()
        DownloadResource("tool", self.SPEC, self.paths, system).apply()
        fetch, mode = system.commands
        self.assertEqual(fetch[0], "curl")
        self.assertIn("https://x/tool-2.0.phar", fetch)
        self.assertIn("--create-dirs", fetch)
        self.assertEqual(mode, ["chmod", "755", str(self.paths.home / ".local" / "bin" / "tool")])


class DownloadExtractTest(RepoTestCase):
    SPEC = DownloadSpec(url="https://x/tool-{version}.tar.gz", version="2.0", dest="~/.local/bin/tool", mode="755", extract="tool-{version}/bin/tool")

    def test_apply_takes_the_file_out_of_the_archive_and_cleans_up(self):
        system = FakeSystem()
        DownloadResource("tool", self.SPEC, self.paths, system).apply()
        folder = self.paths.home / ".local" / "bin" / ".tool.download"
        dest = self.paths.home / ".local" / "bin" / "tool"
        fetch, extract, move, clean, mode = system.commands
        self.assertEqual(fetch[-2:], [str(folder / "archive"), "https://x/tool-2.0.tar.gz"])
        self.assertEqual(extract, ["tar", "--extract", "--file", str(folder / "archive"), "--directory", str(folder), "tool-2.0/bin/tool"])
        self.assertEqual(move, ["mv", "-f", str(folder / "tool-2.0" / "bin" / "tool"), str(dest)])
        self.assertEqual(clean, ["rm", "-rf", str(folder)])
        self.assertEqual(mode, ["chmod", "755", str(dest)])

    def test_a_member_that_starts_with_a_dot_is_taken_as_it_is_stored(self):
        spec = DownloadSpec(url="https://x/a.tar.gz", version="1", dest="~/.local/bin/spf", mode="755", extract="./dist/spf")
        system = FakeSystem()
        DownloadResource("superfile", spec, self.paths, system).apply()
        self.assertEqual(system.commands[1][-1], "./dist/spf")
        self.assertEqual(system.commands[2][2], str(self.paths.home / ".local" / "bin" / ".spf.download" / "dist" / "spf"))


class DownloadUnpackTest(RepoTestCase):
    SPEC = DownloadSpec(url="https://x/tool-{version}.tar.xz", version="2.0", dest="~/.local/tool/{version}", mode="755", unpack=True)

    def test_state_follows_the_folder_named_with_the_version(self):
        resource = DownloadResource("tool", self.SPEC, self.paths, FakeSystem())
        self.assertIs(resource.check().state, State.NEW)
        (self.paths.home / ".local" / "tool" / "2.0").mkdir(parents=True)
        self.assertIs(resource.check().state, State.OK)

    def test_apply_unpacks_without_the_top_folder_and_moves_it_into_place(self):
        system = FakeSystem()
        DownloadResource("tool", self.SPEC, self.paths, system).apply()
        folder = self.paths.home / ".local" / "tool" / ".2.0.download"
        dest = self.paths.home / ".local" / "tool" / "2.0"
        fetch, make, extract, move, clean = system.commands
        self.assertEqual(fetch[-2:], [str(folder / "archive"), "https://x/tool-2.0.tar.xz"])
        self.assertEqual(make, ["mkdir", "-p", str(folder / "tree")])
        self.assertEqual(extract, ["tar", "--extract", "--file", str(folder / "archive"), "--directory", str(folder / "tree"), "--strip-components=1"])
        self.assertEqual(move, ["mv", str(folder / "tree"), str(dest)])
        self.assertEqual(clean, ["rm", "-rf", str(folder)])


    def test_strip_sets_how_many_folders_are_dropped(self):
        spec = DownloadSpec(url="https://x/t.tar.gz", version="2.0", dest="~/.local/tool", mode="755", unpack=True, strip=0)
        system = FakeSystem()
        DownloadResource("tool", spec, self.paths, system).apply()
        self.assertEqual(system.commands[2][-1], "--strip-components=0")

    def test_a_zip_is_unzipped_and_its_top_folder_moved_into_place(self):
        spec = DownloadSpec(url="https://x/t-{version}.zip", version="2.0", dest="~/.local/tool/{version}", mode="755", unpack=True)
        system = FakeSystem()
        DownloadResource("tool", spec, self.paths, system).apply()
        folder = self.paths.home / ".local" / "tool" / ".2.0.download"
        dest = self.paths.home / ".local" / "tool" / "2.0"
        self.assertEqual(system.commands[2], ["unzip", "-q", str(folder / "archive"), "-d", str(folder / "tree")])
        self.assertEqual(system.commands[3], ["sh", "-c", f'mv "{folder / "tree"}"/*/ "{dest}"'])


class SetupTest(RepoTestCase):
    SPEC = SetupSpec(creates="~/.cargo/bin/rustup", command="rustup-init -y")

    def test_state_follows_the_file_the_command_creates(self):
        resource = SetupResource("rust", self.SPEC, self.paths, FakeSystem())
        self.assertIs(resource.check().state, State.NEW)
        self.write(self.paths.home / ".cargo" / "bin" / "rustup")
        self.assertIs(resource.check().state, State.OK)

    def test_apply_runs_the_command_in_a_shell(self):
        system = FakeSystem()
        SetupResource("rust", self.SPEC, self.paths, system).apply()
        self.assertEqual(system.commands, [["sh", "-c", "rustup-init -y"]])


    def test_unless_decides_the_state_and_reads_the_repo(self):
        spec = SetupSpec(None, "tidy", unless="{repo}/check", description="tidies")
        check = ("sh", "-c", f"{self.paths.root.as_posix()}/check")
        done = SetupResource("a", spec, self.paths, FakeSystem(answers={check: (0, "")}))
        self.assertIs(done.check().state, State.OK)
        self.assertIs(SetupResource("a", spec, self.paths, FakeSystem()).check().state, State.NEW)


class ExtensionTest(unittest.TestCase):
    def test_a_pinned_version_is_compared(self):
        editor = SimpleNamespace(installed=lambda: {"ms-vscode.cpptools": "1.26.3"})
        for name, state in {
            "ms-vscode.cpptools": State.OK,
            "ms-vscode.cpptools@1.26.3": State.OK,
            "ms-vscode.cpptools@1.35.6": State.CHANGE,
            "ms-python.python": State.NEW,
        }.items():
            with self.subTest(name=name):
                self.assertEqual(ExtensionResource(name, None, editor).check().state, state)


class SetupOrderTest(unittest.TestCase):
    def test_what_an_app_requires_goes_first(self):
        apps = [
            SimpleNamespace(name="editor", requires=("dev/runtime",)),
            SimpleNamespace(name="other", requires=()),
            SimpleNamespace(name="runtime", requires=("sys/policy", "dev/absent")),
            SimpleNamespace(name="policy", requires=()),
        ]
        self.assertEqual([app.name for app in _required_first(apps)], ["policy", "runtime", "editor", "other"])


class HostnameTest(RepoTestCase):
    def test_compares_with_the_static_name(self):
        same = FakeSystem(answers={("hostnamectl", "--static"): (0, "box\n")})
        other = FakeSystem(answers={("hostnamectl", "--static"): (0, "fedora\n")})
        self.assertIs(HostnameResource("box", same).check().state, State.OK)
        self.assertEqual(HostnameResource("box", other).check().detail, "is 'fedora'")
        self.assertEqual(HostnameResource("box", FakeSystem()).check().detail, "is not set")

    def test_apply_sets_it_with_privileges(self):
        system = FakeSystem()
        HostnameResource("box", system).apply()
        self.assertEqual(system.commands, [["sudo", "hostnamectl", "set-hostname", "box"]])


    def test_macos_uses_the_local_host_name(self):
        system = FakeSystem(platform="mac", answers={("scutil", "--get", "LocalHostName"): (0, "box\n")})
        self.assertIs(HostnameResource("box", system).check().state, State.OK)
        HostnameResource("mini", system).apply()
        self.assertEqual(system.commands, [["sudo", "scutil", "--set", "LocalHostName", "mini"]])


class BrewTest(RepoTestCase):
    def test_installed_when_brew_lists_it(self):
        system = FakeSystem(answers={(BREW, "list", "--formula", "--versions", "colima"): (0, "colima 1.0\n")})
        self.assertTrue(Brew(system).is_installed("colima"))
        self.assertFalse(Brew(system).is_installed("mole"))

    def test_installs_without_sudo(self):
        system = FakeSystem()
        Brew(system).install(["colima", "mole"])
        self.assertEqual(system.commands, [[BREW, "install", "colima", "mole"]])

    def test_weak_deps_cannot_be_skipped(self):
        with self.assertRaises(ConfigError):
            Brew(FakeSystem()).install(["colima"], weak_deps=False)


class NpmTest(RepoTestCase):
    def test_installed_when_npm_lists_it(self):
        listed = FakeSystem(answers={("npm", "ls", "--global", "--depth=0", "pkg"): (0, "")})
        self.assertIs(NpmResource("pkg", listed, self.paths.home).check().state, State.OK)
        self.assertIs(NpmResource("pkg", FakeSystem(), self.paths.home).check().state, State.NEW)

    def test_global_prefix_outside_home_uses_sudo_in_one_call(self):
        system = FakeSystem(answers={("npm", "config", "get", "prefix"): (0, "/usr/local\n")})
        resources = [NpmResource(name, system, self.paths.home) for name in ("a", "b")]
        NpmResource.apply_all(resources)
        self.assertEqual(system.commands, [["sudo", "npm", "install", "--global", "a", "b"]])

    def test_prefix_inside_home_does_not_use_sudo(self):
        prefix = str(self.paths.home / ".npm-global")
        system = FakeSystem(answers={("npm", "config", "get", "prefix"): (0, prefix + "\n")})
        NpmResource("a", system, self.paths.home).apply()
        self.assertEqual(system.commands, [["npm", "install", "--global", "a"]])


class ServiceTest(RepoTestCase):
    def service(self, state: str, enabled: str, active: str = "inactive") -> ServiceResource:
        answers = {
            ("systemctl", "is-enabled", "x.service"): (0, enabled + "\n"),
            ("systemctl", "is-active", "x.service"): (0, active + "\n"),
        }
        return ServiceResource("x.service", state, FakeSystem(answers=answers))

    def test_enabled_needs_the_unit_enabled(self):
        self.assertIs(self.service(ENABLED, "enabled").check().state, State.OK)
        self.assertIs(self.service(ENABLED, "disabled").check().state, State.NEW)

    def test_started_needs_it_enabled_and_running(self):
        self.assertIs(self.service(STARTED, "enabled", "active").check().state, State.OK)
        self.assertIs(self.service(STARTED, "enabled", "inactive").check().state, State.CHANGE)
        self.assertIs(self.service(STARTED, "disabled").check().state, State.NEW)

    def test_disabled_accepts_anything_but_enabled(self):
        self.assertIs(self.service(DISABLED, "disabled").check().state, State.OK)
        self.assertIs(self.service(DISABLED, "not-found").check().state, State.OK)
        self.assertIs(self.service(DISABLED, "enabled").check().state, State.CHANGE)

    def test_apply_uses_systemctl_with_privileges(self):
        for state, expected in [(ENABLED, ["enable"]), (STARTED, ["enable", "--now"]), (DISABLED, ["disable"])]:
            service = self.service(state, "disabled")
            service.apply()
            self.assertEqual(service.system.commands[-1], ["sudo", "systemctl", *expected, "x.service"])

    def test_group_membership(self):
        member = FakeSystem(answers={("getent", "group", "docker"): (0, "docker:x:966:other,tester\n")})
        stranger = FakeSystem(answers={("getent", "group", "docker"): (0, "docker:x:966:other\n")})
        missing = FakeSystem()
        self.assertIs(GroupResource("tester", "docker", member).check().state, State.OK)
        self.assertIs(GroupResource("tester", "docker", stranger).check().state, State.NEW)
        self.assertIs(GroupResource("tester", "docker", missing).check().state, State.SKIP)

    def test_group_apply_adds_the_user(self):
        system = FakeSystem()
        GroupResource("tester", "docker", system).apply()
        self.assertEqual(system.commands, [["sudo", "usermod", "-aG", "docker", "tester"]])


class ReleaseTest(RepoTestCase):
    def test_installs_the_url_with_the_fedora_version_filled_in(self):
        manager = FakeManager()
        release = ReleaseResource("fusion-release", "https://x/fusion-{releasever}.rpm", manager)
        self.assertIs(release.check().state, State.NEW)
        release.apply()
        self.assertEqual(manager.calls, [["https://x/fusion-44.rpm"]])


class SeedTest(RepoTestCase):
    def test_copies_only_when_the_destination_is_missing(self):
        src = self.write(self.paths.config_app / "app" / "rc", "from the repo")
        dest = self.paths.home / ".config" / "app" / "rc"
        seed = SeedResource(src, dest)

        self.assertIs(seed.check().state, State.NEW)
        seed.apply()
        self.assertEqual(dest.read_text(), "from the repo")
        self.assertFalse(dest.is_symlink())

        dest.write_text("changed by the app")
        self.assertIs(seed.check().state, State.OK)


class EtcTest(RepoTestCase):
    def test_states_follow_the_destination(self):
        system = FakeSystem()
        src = self.write(self.paths.config_etc / "a.conf", "one")
        dest = self.paths.system_etc / "a.conf"
        resource = EtcFileResource(src, dest, system)

        self.assertIs(resource.check().state, State.NEW)
        self.write(dest, "one")
        self.assertIs(resource.check().state, State.OK)
        self.write(dest, "two")
        self.assertIs(resource.check().state, State.CHANGE)

    def test_missing_folder_is_skipped(self):
        src = self.write(self.paths.config_etc / "a.conf")
        resource = EtcFileResource(src, self.paths.system_etc / "nope" / "a.conf", FakeSystem())
        self.assertIs(resource.check().state, State.SKIP)

    def test_apply_copies_with_privileges(self):
        system = FakeSystem()
        src = self.write(self.paths.config_etc / "a.conf")
        dest = self.paths.system_etc / "a.conf"
        EtcFileResource(src, dest, system).apply()
        self.assertEqual(system.commands[0][:4], ["sudo", "install", "-D", "-m"])

    def test_folder_entry_may_create_subfolders_but_needs_its_own_folder(self):
        self.write(self.paths.config_etc / "ly" / "xsessions" / "i3.desktop")
        entry = EtcEntry("ly", None, None, None)

        missing = EtcFileResource.from_entry(entry, self.paths, FakeSystem())[0]
        self.assertIs(missing.check().state, State.SKIP)

        (self.paths.system_etc / "ly").mkdir()
        self.assertIs(missing.check().state, State.NEW)

    def test_folder_entry_expands_to_its_files_with_the_hook(self):
        self.write(self.paths.config_etc / "ly" / "config.ini")
        self.write(self.paths.config_etc / "ly" / "sub" / "x.sh")
        entry = EtcEntry("ly", None, None, "reload")
        resources = EtcFileResource.from_entry(entry, self.paths, FakeSystem())
        self.assertEqual(
            sorted(r.dest.relative_to(self.paths.system_etc).as_posix() for r in resources),
            ["ly/config.ini", "ly/sub/x.sh"],
        )
        self.assertEqual({r.hook for r in resources}, {"reload"})


class EtcMacosTest(RepoTestCase):
    def test_copies_with_the_wheel_group_and_without_creating_folders(self):
        src = self.write(self.paths.root / "config" / "dev.tool.plist", "a")
        entry = EtcEntry(None, "config/dev.tool.plist", str(self.paths.system_etc / "dev.tool.plist"), None)
        system = FakeSystem(platform="mac")
        EtcFileResource.from_entry(entry, self.paths, system)[0].apply()
        dest = str(self.paths.system_etc / "dev.tool.plist")
        self.assertEqual(system.commands, [["sudo", "install", "-m", "644", "-o", "root", "-g", "wheel", str(src), dest]])


class PackageUrlTest(RepoTestCase):
    def test_a_package_with_a_url_installs_from_that_url(self):
        manager = FakeManager()
        office = PackageResource("office", manager, "https://x/office-{releasever}.rpm")
        plain = PackageResource("git", manager)
        PackageResource.apply_all([plain, office])
        self.assertEqual(manager.calls, [["git", "https://x/office-44.rpm"]])


class PackageWeakDepsTest(RepoTestCase):
    def test_a_package_without_weak_deps_installs_in_its_own_call(self):
        manager = FakeManager()
        PackageResource.apply_all([PackageResource("godot", manager, weak_deps=False), PackageResource("git", manager)])
        self.assertEqual(manager.calls, [["git"], ["godot"]])
        self.assertEqual(manager.calls_without_weak_deps, [["godot"]])


class PackageTest(RepoTestCase):
    def test_pending_packages_install_in_one_call(self):
        manager = FakeManager(installed=["git"])
        resources = [PackageResource(name, manager) for name in ("git", "zsh", "i3")]
        pending = [r for r in resources if r.pending(r.check())]
        PackageResource.apply_all(pending)
        self.assertEqual(manager.calls, [["zsh", "i3"]])


class SourceTest(RepoTestCase):
    SPEC = SourceSpec(
        git="https://example.test/app.git",
        version="v1",
        versions={},
        prefix="/opt/app/{version}",
        creates="bin/app",
        bin=("bin/app",),
        depends={"fedora": ("cmake", "gcc")},
        build=("make",),
        install=("make PREFIX={prefix} install",),
    )

    def resource(self, system, manager, prefix: str = "/opt/app/{version}", version: str = "v1") -> SourceResource:
        spec = SourceSpec(**{**self.SPEC.__dict__, "prefix": prefix})
        return SourceResource("app", spec, version, "fedora", self.paths, system, manager)

    def test_state_depends_on_the_marker_file(self):
        prefix = self.paths.home / "opt" / "v1"
        resource = self.resource(FakeSystem(), FakeManager(), str(self.paths.home / "opt" / "{version}"))
        self.assertIs(resource.check().state, State.NEW)
        self.write(prefix / "bin" / "app")
        self.assertIs(resource.check().state, State.OK)

    def test_apply_installs_missing_dependencies_then_fetches_builds_installs(self):
        system, manager = FakeSystem(), FakeManager(installed=["gcc"])
        self.resource(system, manager).apply()

        self.assertEqual(manager.calls, [["cmake"]])
        self.assertEqual([c[0] for c in system.commands[:4]], ["git"] * 4)
        self.assertIn("fetch", system.commands[2])
        self.assertIn("v1", system.commands[2])
        self.assertEqual(system.commands[4], ["sh", "-c", "make"])
        self.assertEqual(system.commands[5], ["sudo", "sh", "-c", f"make PREFIX={Path('/opt/app/v1')} install"])

    def test_each_version_has_its_own_prefix_and_ref(self):
        system = FakeSystem()
        spec = SourceSpec(**{**self.SPEC.__dict__, "versions": {"v2": "abc123"}})
        resource = SourceResource("app", spec, "v2", "fedora", self.paths, system, FakeManager())
        resource.apply()
        self.assertEqual(resource.prefix, Path("/opt/app/v2"))
        self.assertIn("abc123", system.commands[2])

    def test_install_under_home_does_not_use_sudo(self):
        system = FakeSystem()
        self.resource(system, FakeManager(), "~/apps/{version}").apply()
        self.assertNotIn("sudo", system.commands[-1])


class LoginShellTest(RepoTestCase):
    def system(self, shell: str, found: str = "/usr/bin/zsh") -> FakeSystem:
        class Found(FakeSystem):
            def which(self, name):
                return found

        return Found(answers={("getent", "passwd", "iardo"): (0, f"iardo:x:1000:1000::/home/iardo:{shell}\n")})

    def test_compares_with_the_shell_of_the_user(self):
        self.assertIs(LoginShellResource("iardo", "zsh", self.system("/usr/bin/zsh")).check().state, State.OK)
        self.assertEqual(LoginShellResource("iardo", "zsh", self.system("/bin/bash")).check().detail, "is /bin/bash")

    def test_a_shell_not_installed_yet_is_a_change(self):
        check = LoginShellResource("iardo", "zsh", FakeSystem()).check()
        self.assertIs(check.state, State.CHANGE)
        self.assertIn("not installed yet", check.detail)

    def test_apply_sets_the_real_path_with_privileges(self):
        system = self.system("/bin/bash")
        LoginShellResource("iardo", "zsh", system).apply()
        self.assertEqual(system.commands, [["sudo", "usermod", "--shell", os.path.realpath("/usr/bin/zsh"), "iardo"]])
