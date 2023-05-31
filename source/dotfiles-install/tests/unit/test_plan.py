import unittest
from dataclasses import replace

from engine.config.catalog import Catalog
from engine.config.host import AppRef, EtcEntry, Host
from engine.flow.context import Context
from engine.globals.errors import CommandError, ConfigError
from engine.flow.executor import _run_hooks, apply_plan
from engine.flow.plan import build_plan

from helpers.support import block, FakeManager, FakeSystem, RepoTestCase


def app_ref(item: str) -> AppRef:
    name, _, version = item.partition("@")
    return AppRef(name, version or None)


class PlanTest(RepoTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.write(self.paths.config_app / "zsh" / "zshrc", "rc")
        self.write(self.paths.config_etc / "ly" / "config.ini", "ini")
        (self.paths.system_etc / "ly").mkdir()
        self.write(self.paths.catalog / "zsh.yml", block("package:\n  fedora: zsh\nlinks:\n  zshrc: ~/.zshrc\n"))
        self.write(self.paths.catalog / "htop.yml", block("package:\n  fedora: htop\n"))
        self.system = FakeSystem()
        self.manager = FakeManager(installed=["htop"])

    def context(self, apps=("zsh", "htop"), etc=(), hw=(), sys=(), dev=()) -> Context:
        refs = tuple(app_ref(a) for a in apps)
        host = Host("h", "box", "gnu", "fedora", refs, tuple(etc), {"reload": "echo reload now"})
        host = replace(host, hw=tuple(hw), sys=tuple(sys), dev=tuple(dev), machine_name="box")
        return Context(self.paths, self.system, host, Catalog(self.paths, "gnu"), _manager=self.manager)

    def etc_entry(self):
        return EtcEntry("ly", None, None, "reload")

    def test_plan_lists_each_phase_in_order(self):
        plan = build_plan(self.context(etc=[self.etc_entry()]), ["etc", "links", "packages"])
        self.assertEqual([p.phase.name for p in plan.phases], ["packages", "links", "etc"])
        self.assertFalse(plan.in_sync())

    def test_app_without_install_keys_is_config_only(self):
        self.write(self.paths.catalog / "xdg.yml", block("links:\n  f: ~/.f\n"))
        self.write(self.paths.config_app / "xdg" / "f")
        plan = build_plan(self.context(apps=["xdg"]), ["packages", "links"])
        self.assertEqual([len(p.entries) for p in plan.phases], [0, 1])

    def test_apply_installs_links_copies_and_runs_each_hook_once(self):
        context = self.context(etc=[self.etc_entry()])
        apply_plan(build_plan(context, ["packages", "links", "etc"]), self.system, out=lambda line: None)

        self.assertEqual(self.manager.calls, [["zsh"]])
        self.assertTrue((self.paths.home / ".zshrc").is_symlink())
        installs = [c for c in self.system.commands if c[:2] == ["sudo", "install"]]
        hooks = [c for c in self.system.commands if c == ["sudo", "echo", "reload", "now"]]
        self.assertEqual((len(installs), len(hooks)), (1, 1))

    def test_second_plan_is_in_sync_once_applied(self):
        context = self.context()
        apply_plan(build_plan(context, ["packages", "links"]), self.system, out=lambda line: None)
        self.assertTrue(build_plan(context, ["packages", "links"]).in_sync())

    def test_app_filter_limits_the_apps(self):
        plan = build_plan(self.context(), ["packages"], only_apps=["htop"])
        self.assertEqual([e.resource.label() for e in plan.entries()], ["htop"])

    def test_app_filter_rejects_an_app_the_host_does_not_list(self):
        with self.assertRaisesRegex(ConfigError, "does not list"):
            build_plan(self.context(), ["packages"], only_apps=["nope"])

    def source_app(self):
        self.write(
            self.paths.catalog / "zig.yml",
            block("source:\n  git: g\n  version: '1'\n  prefix: ~/.local/zig/{version}\n  creates: bin/zig\n  bin: [bin/zig]\n"),
        )

    def test_each_listed_version_gets_a_source_and_the_first_is_exposed(self):
        self.source_app()
        plan = build_plan(self.context(apps=["zig@1", "zig@2"]), ["sources", "links"])
        sources, links = plan.phases
        self.assertEqual([e.resource.version for e in sources.entries], ["1", "2"])
        self.assertEqual(len(links.entries), 1)
        link = links.entries[0].resource
        self.assertEqual(link.dest, self.paths.home / ".local" / "bin" / "zig")
        self.assertEqual(link.src, self.paths.home / ".local" / "zig" / "1" / "bin" / "zig")

    def test_without_a_version_the_catalog_default_is_used(self):
        self.source_app()
        plan = build_plan(self.context(apps=["zig"]), ["sources"])
        self.assertEqual([e.resource.version for e in plan.entries()], ["1"])

    def test_a_packaged_app_cannot_have_a_version(self):
        with self.assertRaisesRegex(ConfigError, "cannot have a version"):
            build_plan(self.context(apps=["htop@1"]), ["packages"])

    def test_app_filter_accepts_name_or_name_at_version(self):
        self.source_app()
        context = self.context(apps=["zig@1", "zig@2"])
        self.assertEqual(len(build_plan(context, ["sources"], only_apps=["zig"]).entries()), 2)
        self.assertEqual(len(build_plan(context, ["sources"], only_apps=["zig@2"]).entries()), 1)

    def test_star_links_every_visible_file_of_a_folder(self):
        self.write(self.paths.root / "static" / "font" / "a.ttf")
        self.write(self.paths.root / "static" / "font" / "b.otf")
        self.write(self.paths.root / "static" / "font" / ".gitkeep")
        self.write(self.paths.catalog / "fonts.yml", block("config: static/font\nlinks:\n  '*': ~/.fonts\n"))
        plan = build_plan(self.context(apps=["fonts"]), ["links"])
        self.assertEqual(
            sorted(e.resource.dest.name for e in plan.entries()),
            ["a.ttf", "b.otf"],
        )

    def test_seeds_are_a_phase_of_their_own(self):
        self.write(self.paths.config_app / "tool" / "rc", "x")
        self.write(self.paths.catalog / "tool.yml", block("seeds:\n  rc: ~/.config/tool/rc\n"))
        plan = build_plan(self.context(apps=["tool"]), ["links", "seeds"])
        self.assertEqual([(p.phase.name, len(p.entries)) for p in plan.phases], [("links", 0), ("seeds", 1)])

    def repo_app(self):
        self.write(self.paths.repos / "tool.repo", "[tool]\n")
        self.write(self.paths.repos / "tool.yml", "file: tool.repo\n")
        self.write(self.paths.repos / "fusion.yml", "release:\n  name: fusion-release\n  url: https://x/{releasever}.rpm\n")
        self.write(self.paths.catalog / "tool.yml", block("package:\n  fedora: tool\nrepo:\n  fedora: [tool, fusion]\n"))
        self.write(self.paths.catalog / "tool2.yml", block("package:\n  fedora: tool2\nrepo:\n  fedora: tool\n"))

    def test_repositories_come_first_and_are_shared_between_apps(self):
        self.repo_app()
        plan = build_plan(self.context(apps=["tool", "tool2"]), ["packages", "repos"])
        self.assertEqual([p.phase.name for p in plan.phases], ["repos", "packages"])
        repos = plan.phases[0].entries
        self.assertEqual(len(repos), 2)
        self.assertEqual(repos[0].resource.dest, self.paths.system_etc / "yum.repos.d" / "tool.repo")

    def test_apply_adds_the_repositories_before_installing_packages(self):
        self.repo_app()
        (self.paths.system_etc / "yum.repos.d").mkdir()
        context = self.context(apps=["tool"])
        apply_plan(build_plan(context, ["repos", "packages"]), self.system, out=lambda line: None)

        self.assertEqual(self.manager.calls, [["https://x/44.rpm"], ["tool"]])
        self.assertTrue(any(c[:2] == ["sudo", "install"] for c in self.system.commands))

    def test_services_and_groups_are_a_phase_after_etc(self):
        self.write(self.paths.catalog / "box.yml", block("services:\n  start: [a.service]\n  disable: [b.service]\ngroups: [docker]\n"))
        plan = build_plan(self.context(apps=["box"]), ["services", "etc"])
        self.assertEqual([p.phase.name for p in plan.phases], ["etc", "services"])
        labels = [e.resource.label() for e in plan.phases[1].entries]
        self.assertEqual(labels, ["a.service started", "b.service disabled", "tester in docker"])

    def test_hardware_installs_with_the_packages_and_can_be_filtered_by_name(self):
        self.write(self.paths.catalog_for("hw") / "wifi-firmware.yml", block("package:\n  fedora: wifi-firmware\n"))
        context = self.context(apps=["htop"], hw=["wifi-firmware"])

        plan = build_plan(context, ["packages"])
        self.assertEqual([e.resource.label() for e in plan.entries()], ["htop", "wifi-firmware"])
        only = build_plan(context, ["packages"], only_apps=["wifi-firmware"])
        self.assertEqual([e.resource.label() for e in only.entries()], ["wifi-firmware"])

    def test_sys_and_dev_install_from_their_own_folders(self):
        self.write(self.paths.catalog_for("sys") / "curl.yml", block("package:\n  fedora: curl\n"))
        self.write(self.paths.catalog_for("dev") / "cpp.yml", block("package:\n  fedora: [clang, cmake]\n"))
        plan = build_plan(self.context(apps=["htop"], sys=["curl"], dev=["cpp"]), ["packages"])
        self.assertEqual([e.resource.label() for e in plan.entries()], ["htop", "curl", "clang", "cmake"])

    def test_downloads_npm_and_the_machine_name_are_phases(self):
        self.write(self.paths.catalog / "tool.yml", block("download:\n  url: https://x/{version}\n  version: '1'\n  dest: ~/bin/tool\n"))
        context = self.context(apps=["tool"])
        context.host = replace(context.host, npm=("typescript",))
        plan = build_plan(context, ["machine", "npm", "downloads"])
        self.assertEqual([p.phase.name for p in plan.phases], ["downloads", "npm", "machine"])
        self.assertEqual([e.resource.label() for e in plan.entries()][1:], ["typescript", "hostname box"])

    def test_npm_runs_after_the_links_so_its_prefix_is_in_place(self):
        from engine.flow.phases import PHASE_BUILDERS

        phases = list(PHASE_BUILDERS)
        self.assertLess(phases.index("links"), phases.index("npm"))

    def test_app_filters_leave_out_the_host_level_phases(self):
        from engine.flow.phases import PHASES_APP

        self.assertNotIn("machine", PHASES_APP)
        self.assertNotIn("npm", PHASES_APP)

    def test_required_entries_are_added_with_their_reason(self):
        self.write(self.paths.catalog / "tool.yml", block("requires: [dev/php, dev/zip]\npackage:\n  fedora: tool\n"))
        self.write(self.paths.catalog_for("dev") / "php.yml", block("requires: [dev/zip]\npackage:\n  fedora: php-cli\n"))
        self.write(self.paths.catalog_for("dev") / "zip.yml", block("package:\n  fedora: zip\n"))
        plan = build_plan(self.context(apps=["tool"]), ["packages"])
        self.assertEqual([e.resource.label() for e in plan.entries()], ["tool", "php-cli", "zip"])
        self.assertEqual(plan.extras, ("dev/php, needed by tool", "dev/zip, needed by tool"))

    def test_a_requirement_the_host_already_lists_is_not_an_extra(self):
        self.write(self.paths.catalog / "tool.yml", block("requires: [dev/php]\npackage:\n  fedora: tool\n"))
        self.write(self.paths.catalog_for("dev") / "php.yml", block("package:\n  fedora: php-cli\n"))
        plan = build_plan(self.context(apps=["tool"], dev=["php"]), ["packages"])
        self.assertEqual(plan.extras, ())
        self.assertEqual(len(plan.entries()), 2)

    def test_filtering_one_app_still_brings_what_it_requires(self):
        self.write(self.paths.catalog / "tool.yml", block("requires: [dev/php]\npackage:\n  fedora: tool\n"))
        self.write(self.paths.catalog_for("dev") / "php.yml", block("package:\n  fedora: php-cli\n"))
        plan = build_plan(self.context(apps=["tool"], dev=["php"]), ["packages"], only_apps=["tool"])
        self.assertEqual(plan.extras, ("dev/php, needed by tool",))

    def test_unlisted_packages_are_the_user_ones_nothing_declares(self):
        from engine.flow.unlisted import find_unlisted

        context = self.context(apps=["htop"])
        context.host = replace(context.host, ignore=("kmod-*",))
        context._manager = FakeManager(user_chosen=["htop", "stray", "Another", "kmod-nvidia-1"])
        self.assertEqual(find_unlisted(context), ["Another", "stray"])

    def test_what_an_earlier_phase_creates_is_checked_again_before_its_phase(self):
        from dataclasses import dataclass
        from typing import ClassVar

        from engine.flow.phases import Phase
        from engine.flow.plan import Entry, Plan, PlannedPhase
        from engine.resources.base import Check, Resource, State

        created = []

        @dataclass
        class Creates(Resource):
            phase: ClassVar[str] = "first"

            def label(self): return "creates"
            def check(self): return Check(State.NEW)
            def apply(self):
                created.append("folder")
                return "created"

        @dataclass
        class Needs(Resource):
            phase: ClassVar[str] = "second"

            def label(self): return "needs"
            def check(self): return Check(State.NEW if created else State.SKIP, "")
            def apply(self):
                created.append("file")
                return "needed"

        first, second = Creates(), Needs()
        plan = Plan((
            PlannedPhase(Phase("first", [first]), (Entry(first, first.check()),)),
            PlannedPhase(Phase("second", [second]), (Entry(second, second.check()),)),
        ))
        self.assertIs(plan.phases[1].entries[0].check.state, State.SKIP)
        apply_plan(plan, self.system, out=lambda line: None)
        self.assertEqual(created, ["folder", "file"])

    def test_two_apps_cannot_link_the_same_destination(self):
        self.write(self.paths.catalog / "bash.yml", block("links:\n  rc: ~/.zshrc\n"))
        self.write(self.paths.config_app / "bash" / "rc")
        with self.assertRaisesRegex(ConfigError, "linked by both"):
            build_plan(self.context(apps=["zsh", "bash"]), ["links"])

    def test_missing_link_source_is_an_error(self):
        self.write(self.paths.catalog / "ghost.yml", block("links:\n  nothing: ~/.nothing\n"))
        with self.assertRaisesRegex(ConfigError, "does not exist"):
            build_plan(self.context(apps=["ghost"]), ["links"])


class HookFailureTest(unittest.TestCase):
    def test_a_failed_hook_is_recorded_and_the_next_one_still_runs(self):
        class Failing(FakeSystem):
            def run_privileged(self, command, cwd=None):
                self.commands.append(list(command))
                if command[0] == "first":
                    raise CommandError("'first' exited with 1")

        system = Failing()
        failed = _run_hooks({"one": "first", "two": "second"}, {"one", "two"}, system, lambda line: None)
        self.assertEqual([command[0] for command in system.commands], ["first", "second"])
        self.assertEqual(len(failed), 1)
        self.assertIn("hook 'one'", failed[0])
