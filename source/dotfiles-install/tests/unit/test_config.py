import unittest
from engine.config.catalog import AppDefinition, Catalog, InstallMethod, PackageRef, SetupSpec, load_app
from engine.config.host import build_host, AppRef, discover_hosts, load_host, select_host
from engine.globals.errors import ConfigError

from helpers.support import block, RepoTestCase

HOST = """\
machine_label: box
machine_name: box-pc
platform: gnu
distribution: fedora
apps: [zsh]
etc:
  - path: ly
    on_change: reload
hooks:
  reload: echo reload
"""


class HostTest(RepoTestCase):
    def host_folder(self, name: str, content: str):
        self.write(self.paths.hosts / name / "manifest.yml", content)
        return self.paths.hosts / name

    def test_loads_a_valid_manifest(self):
        host = load_host(self.host_folder("box-gnu", HOST))
        self.assertEqual((host.id, host.machine_label, host.apps), ("box-gnu", "box", (AppRef("zsh"),)))
        self.assertEqual(host.etc[0].on_change, "reload")

    def test_rejects_unknown_keys(self):
        with self.assertRaisesRegex(ConfigError, "unknown keys"):
            load_host(self.host_folder("box-gnu", HOST + "bogus: 1\n"))

    def test_rejects_hook_that_is_not_defined(self):
        with self.assertRaisesRegex(ConfigError, "not defined in hooks"):
            load_host(self.host_folder("box-gnu", HOST.replace("reload: echo reload", "other: echo")))

    def test_rejects_etc_entry_with_path_and_src(self):
        with self.assertRaisesRegex(ConfigError, "needs path"):
            load_host(self.host_folder("box-gnu", HOST.replace("- path: ly", "- path: ly\n    src: a\n    dest: /b")))

    def test_apps_can_name_a_version(self):
        host = load_host(self.host_folder("box-gnu", HOST.replace("apps: [zsh]", "apps: [zig@0.13.0, zig@0.14.0, zsh]")))
        self.assertEqual(host.apps, (AppRef("zig", "0.13.0"), AppRef("zig", "0.14.0"), AppRef("zsh")))
        self.assertEqual(str(host.apps[0]), "zig@0.13.0")

    def test_rejects_a_repeated_app_version(self):
        with self.assertRaisesRegex(ConfigError, "listed twice"):
            load_host(self.host_folder("box-gnu", HOST.replace("apps: [zsh]", "apps: [zig@1, zig@1]")))

    def test_rejects_an_empty_version(self):
        with self.assertRaisesRegex(ConfigError, "name@version"):
            load_host(self.host_folder("box-gnu", HOST.replace("apps: [zsh]", "apps: [zig@]")))

    def test_an_app_name_may_start_with_an_at_sign(self):
        host = load_host(self.host_folder("box-gnu", HOST.replace("apps: [zsh]", "apps: ['@group', '@group@2']")))
        self.assertEqual(host.apps, (AppRef("@group"), AppRef("@group", "2")))

    def test_rejects_an_app_that_is_only_an_at_sign(self):
        with self.assertRaisesRegex(ConfigError, "name@version"):
            load_host(self.host_folder("box-gnu", HOST.replace("apps: [zsh]", "apps: ['@']")))

    def test_hw_is_a_list_of_names_of_its_own(self):
        host = load_host(self.host_folder("box-gnu", HOST + "hw: [wifi-firmware, gpu-firmware]\n"))
        self.assertEqual(host.hw, ("wifi-firmware", "gpu-firmware"))
        self.assertEqual(load_host(self.host_folder("other-gnu", HOST)).hw, ())

    def test_every_named_category_is_loaded_with_its_own_key(self):
        host = load_host(self.host_folder("box-gnu", HOST + "sys: [curl]\ndev: [cpp, golang]\n"))
        self.assertEqual((host.sys, host.dev), (("curl",), ("cpp", "golang")))
        self.assertEqual(host.named(), [("sys", "curl"), ("dev", "cpp"), ("dev", "golang")])

    def test_rejects_a_name_listed_twice_in_a_category(self):
        for category in ("hw", "sys", "dev"):
            with self.assertRaisesRegex(ConfigError, f"{category} .* is listed twice"):
                load_host(self.host_folder(f"box-{category}", HOST + f"{category}: [a, a]\n"))

    def test_npm_is_a_plain_list_of_packages(self):
        host = load_host(self.host_folder("box-gnu", HOST + "npm: [typescript, prettier]\n"))
        self.assertEqual(host.npm, ("typescript", "prettier"))
        with self.assertRaisesRegex(ConfigError, "npm .* is listed twice"):
            load_host(self.host_folder("other-gnu", HOST + "npm: [a, a]\n"))

    def test_ignore_is_a_list_of_patterns(self):
        host = load_host(self.host_folder("box-gnu", HOST + "ignore: ['kmod-*']\n"))
        self.assertEqual(host.ignore, ("kmod-*",))

    def test_the_machine_name_is_its_own_required_field(self):
        host = load_host(self.host_folder("box-gnu", HOST))
        self.assertEqual((host.machine_label, host.machine_name), ("box", "box-pc"))
        with self.assertRaisesRegex(ConfigError, "'machine_name' is required"):
            load_host(self.host_folder("other-gnu", HOST.replace("machine_name: box-pc\n", "")))

    def test_a_host_inherits_adds_and_overrides(self):
        self.host_folder("base-gnu", HOST.replace("apps: [zsh]", "apps: [zsh, git]\nsys: [curl]") + "ignore: [a-*]\n")
        self.host_folder("test-gnu", "extends: base-gnu\nmachine_label: box-test\nmachine_name: box-test-pc\napps: [bash]\nhooks:\n  more: echo more\n")
        host = discover_hosts(self.paths)["test-gnu"]
        self.assertEqual([str(ref) for ref in host.apps], ["zsh", "git", "bash"])
        self.assertEqual((host.machine_label, host.machine_name, host.sys, host.ignore), ("box-test", "box-test-pc", ("curl",), ("a-*",)))
        self.assertEqual(sorted(host.hooks), ["more", "reload"])
        self.assertEqual(host.etc[0].path, "ly")

    def test_exclude_removes_by_name_or_pattern_and_etc_by_path(self):
        base = HOST.replace("apps: [zsh]", "apps: [zsh, git, zig@1, zig@2]\nhw: [a-firmware, b-firmware, gpu]")
        self.host_folder("base-gnu", base)
        self.host_folder("test-gnu", "extends: base-gnu\nexclude:\n  apps: [git, zig]\n  hw: ['*-firmware']\n  etc: [ly]\n")
        host = discover_hosts(self.paths)["test-gnu"]
        self.assertEqual([str(ref) for ref in host.apps], ["zsh"])
        self.assertEqual((host.hw, host.etc), (("gpu",), ()))

    def test_an_etc_entry_replaces_the_inherited_one_with_the_same_destination(self):
        self.host_folder("base-gnu", HOST)
        self.host_folder("test-gnu", "extends: base-gnu\netc:\n  - src: other/ly\n    dest: /etc/ly\n")
        host = discover_hosts(self.paths)["test-gnu"]
        self.assertEqual([(entry.src, entry.dest) for entry in host.etc], [("other/ly", "/etc/ly")])

    def test_a_grandchild_gets_what_its_parent_already_excluded(self):
        self.host_folder("a-gnu", HOST.replace("apps: [zsh]", "apps: [zsh, git]"))
        self.host_folder("b-gnu", "extends: a-gnu\nexclude:\n  apps: [git]\n")
        self.host_folder("c-gnu", "extends: b-gnu\napps: [bash]\n")
        self.assertEqual([str(ref) for ref in discover_hosts(self.paths)["c-gnu"].apps], ["zsh", "bash"])

    def test_extends_needs_a_host_that_exists_and_no_loops(self):
        self.host_folder("lost-gnu", "extends: nowhere-gnu\n")
        with self.assertRaisesRegex(ConfigError, "not a host with a manifest"):
            discover_hosts(self.paths)
        self.host_folder("lost-gnu", "extends: loop-gnu\n")
        self.host_folder("loop-gnu", "extends: lost-gnu\n")
        with self.assertRaisesRegex(ConfigError, "makes a loop"):
            discover_hosts(self.paths)

    def test_exclude_only_knows_the_sections_of_a_host(self):
        self.host_folder("base-gnu", HOST)
        self.host_folder("test-gnu", "extends: base-gnu\nexclude:\n  hooks: [reload]\n")
        with self.assertRaisesRegex(ConfigError, "unknown keys"):
            discover_hosts(self.paths)

    def test_ignores_empty_manifests(self):
        self.host_folder("box-gnu", HOST)
        self.host_folder("box-win", "")
        self.assertEqual(list(discover_hosts(self.paths)), ["box-gnu"])

    def test_picks_the_host_for_the_platform(self):
        self.host_folder("box-gnu", HOST)
        hosts = discover_hosts(self.paths)
        self.assertEqual(select_host(hosts, None, "gnu").id, "box-gnu")
        with self.assertRaisesRegex(ConfigError, "cannot pick"):
            select_host(hosts, None, "win")
        with self.assertRaisesRegex(ConfigError, "unknown host"):
            select_host(hosts, "nope", "gnu")


class HostPlatformTest(unittest.TestCase):
    def host(self, **extra):
        return build_host("h", {"machine_label": "h", "machine_name": "h", "platform": "mac", "distribution": "macos", **extra})

    def test_the_distribution_must_belong_to_the_platform(self):
        with self.assertRaisesRegex(ConfigError, "distribution of platform 'mac'"):
            self.host(distribution="fedora")

    def test_a_host_cannot_ask_for_what_its_platform_lacks(self):
        with self.assertRaisesRegex(ConfigError, "'shell' does not work"):
            self.host(shell="zsh")


class CatalogTest(RepoTestCase):
    def app(self, name: str, content: str) -> AppDefinition:
        self.write(self.paths.catalog / f"{name}.yml", block(content))
        return load_app(self.paths, name, "app", "gnu")

    def test_package_wins_over_source(self):
        app = self.app("a", "package:\n  fedora: [x, y]\nsource: {git: g, version: r, prefix: /opt/a, creates: bin/a}\n")
        self.assertIs(app.method("fedora"), InstallMethod.PACKAGE)
        self.assertEqual(app.packages["fedora"], (PackageRef("x"), PackageRef("y")))
        self.assertIs(app.method("arch"), InstallMethod.SOURCE)

    def test_a_package_can_come_from_a_url(self):
        app = self.app("a", "package:\n  fedora:\n    name: office\n    url: https://x/office.rpm\n")
        self.assertEqual(app.packages["fedora"], (PackageRef("office", "https://x/office.rpm"),))

    def test_a_download_can_take_a_file_out_of_an_archive(self):
        app = self.app("a", "download:\n  url: https://x/a.tar.gz\n  version: '1'\n  dest: ~/bin/a\n  extract: a-1/a\n")
        self.assertEqual(app.download.extract, "a-1/a")
        self.assertIsNone(self.app("b", "download:\n  url: https://x/b\n  version: '1'\n  dest: ~/bin/b\n").download.extract)

    def test_a_download_can_unpack_a_whole_archive_and_expose_files(self):
        app = self.app("a", "download:\n  url: https://x/a.tar.gz\n  version: '1'\n  dest: ~/.local/a/{version}\n  unpack: true\n  bin: [bin/a]\n")
        self.assertTrue(app.download.unpack)
        self.assertEqual(app.download.bin, ("bin/a",))

    def test_strip_needs_unpack_and_a_whole_number(self):
        base = "download:\n  url: https://x/a\n  version: '1'\n  dest: ~/a\n"
        with self.assertRaisesRegex(ConfigError, "strip needs unpack"):
            self.app("a", base + "  strip: 0\n")
        with self.assertRaisesRegex(ConfigError, "strip must be a whole number"):
            self.app("b", base + "  unpack: true\n  strip: -1\n")
        self.assertEqual(self.app("c", base + "  unpack: true\n  strip: 0\n").download.strip, 0)

    def test_unpack_cannot_be_mixed_with_extract_and_bin_needs_it(self):
        base = "download:\n  url: https://x/a\n  version: '1'\n  dest: ~/a\n"
        with self.assertRaisesRegex(ConfigError, "cannot be used together"):
            self.app("a", base + "  unpack: true\n  extract: a\n")
        with self.assertRaisesRegex(ConfigError, "bin needs unpack"):
            self.app("b", base + "  bin: [a]\n")
        with self.assertRaisesRegex(ConfigError, "unpack must be true or false"):
            self.app("c", base + "  unpack: maybe\n")

    def test_an_app_can_run_a_setup_command_once(self):
        app = self.app("a", "package:\n  fedora: a\nsetup:\n  creates: ~/.a/bin/a\n  command: a-init -y\n")
        self.assertEqual(app.setup, SetupSpec("~/.a/bin/a", "a-init -y"))
        self.assertIsNone(self.app("b", "package:\n  fedora: b\n").setup)

    def test_a_setup_needs_both_keys(self):
        with self.assertRaisesRegex(ConfigError, "'command' is required"):
            self.app("a", "setup:\n  creates: ~/.a\n")

    def test_a_setup_needs_one_way_to_know_it_is_done(self):
        for keys in ("", "  creates: ~/.a\n  unless: a-check\n"):
            with self.assertRaisesRegex(ConfigError, "either 'creates' or 'unless'"):
                self.app("a", f"setup:\n  command: a-init\n{keys}")

    def test_a_package_can_skip_its_weak_dependencies(self):
        app = self.app("a", "package:\n  fedora:\n    name: godot\n    weak_deps: false\n")
        self.assertEqual(app.packages["fedora"], (PackageRef("godot", None, False),))

    def test_weak_deps_must_be_true_or_false(self):
        with self.assertRaisesRegex(ConfigError, "weak_deps must be true or false"):
            self.app("a", "package:\n  fedora:\n    name: godot\n    weak_deps: no thanks\n")

    def test_a_package_url_needs_a_name(self):
        with self.assertRaisesRegex(ConfigError, "'name' is required"):
            self.app("a", "package:\n  fedora:\n    url: https://x/office.rpm\n")

    def test_a_download_has_a_default_mode(self):
        app = self.app("a", "download:\n  url: https://x/{version}\n  version: '1'\n  dest: ~/bin/a\n")
        self.assertEqual((app.download.version, app.download.mode), ("1", "755"))
        self.assertIs(app.method("fedora"), InstallMethod.DOWNLOAD)

    def test_a_download_needs_its_destination(self):
        with self.assertRaisesRegex(ConfigError, "'dest' is required"):
            self.app("a", "download:\n  url: https://x\n  version: '1'\n")

    def test_requires_must_name_a_category(self):
        app = self.app("a", "requires: [dev/php]\n")
        self.assertEqual(app.requires, ("dev/php",))
        with self.assertRaisesRegex(ConfigError, "category/name"):
            self.app("b", "requires: [php]\n")

    def test_services_and_groups(self):
        app = self.app("a", "services:\n  start: [docker.service]\n  disable: lightdm.service\ngroups: [docker]\n")
        self.assertEqual(app.services, {"start": ("docker.service",), "disable": ("lightdm.service",)})
        self.assertEqual(app.groups, ("docker",))

    def test_services_only_know_enable_start_and_disable(self):
        with self.assertRaisesRegex(ConfigError, "unknown keys"):
            self.app("a", "services:\n  restart: [x.service]\n")

    def test_config_only_app_has_no_method(self):
        self.assertIsNone(self.app("a", "links:\n  f: ~/.f\n").method("fedora"))

    def test_a_distribution_of_another_platform_is_an_error(self):
        with self.assertRaisesRegex(ConfigError, "unknown keys \\['macos'\\]"):
            self.app("a", "package:\n  macos: x\n")

    def platform_app(self, content: str, platform: str) -> AppDefinition:
        self.write(self.paths.catalog / "a.yml", content)
        return load_app(self.paths, "a", "app", platform)

    def test_each_platform_sees_its_block_and_what_is_shared(self):
        content = "links:\n  rc: ~/.rc\ngnu:\n  package: {fedora: a}\n  links:\n    x: ~/.x\nmac:\n  package: {macos: b}\n"
        gnu, mac = self.platform_app(content, "gnu"), self.platform_app(content, "mac")
        self.assertEqual(gnu.links, {"rc": "~/.rc", "x": "~/.x"})
        self.assertEqual(mac.links, {"rc": "~/.rc"})
        self.assertEqual(mac.packages, {"macos": (PackageRef("b"),)})

    def test_an_app_without_the_block_of_the_platform_is_not_supported(self):
        with self.assertRaisesRegex(ConfigError, "has no 'mac' block"):
            self.platform_app("gnu:\n  package: {fedora: a}\n", "mac")

    def test_a_key_the_platform_cannot_honor_is_an_error_on_every_platform(self):
        with self.assertRaisesRegex(ConfigError, "mac: unknown keys \\['services'\\]"):
            self.platform_app("gnu: {}\nmac:\n  services: {start: [a]}\n", "gnu")

    def test_the_install_keys_cannot_be_outside_a_block(self):
        with self.assertRaisesRegex(ConfigError, "unknown keys \\['package'\\]"):
            self.platform_app("package: {fedora: a}\ngnu: {}\n", "gnu")

    def repo(self, name: str, content: str):
        self.write(self.paths.repos / f"{name}.yml", content)
        return Catalog(self.paths, "gnu").repo(name)

    def test_a_repository_can_be_a_file_to_copy(self):
        self.write(self.paths.repos / "docker.repo", "[docker]\n")
        repo = self.repo("docker", "file: docker.repo\n")
        self.assertEqual((repo.file, repo.dest), ("docker.repo", "docker.repo"))

    def test_a_repository_file_can_choose_its_name_in_the_system(self):
        self.write(self.paths.repos / "zellij.repo", "[z]\n")
        self.assertEqual(self.repo("zellij", "file: zellij.repo\ndest: copr-zellij.repo\n").dest, "copr-zellij.repo")

    def test_a_repository_can_be_a_release_package(self):
        repo = self.repo("fusion", "release:\n  name: fusion-release\n  url: https://x/{releasever}.rpm\n")
        self.assertEqual((repo.release_name, repo.release_url), ("fusion-release", "https://x/{releasever}.rpm"))

    def test_a_repository_needs_exactly_one_kind(self):
        with self.assertRaisesRegex(ConfigError, "either 'file' or 'release'"):
            self.repo("none", "dest: x.repo\n")

    def test_a_repository_file_must_exist(self):
        with self.assertRaisesRegex(ConfigError, "does not exist"):
            self.repo("ghost", "file: ghost.repo\n")

    def test_each_category_has_its_own_folder(self):
        self.write(self.paths.catalog_for("hw") / "wifi-firmware.yml", block("package:\n  fedora: wifi-firmware\n"))
        catalog = Catalog(self.paths, "gnu")
        self.assertEqual(catalog.get("wifi-firmware", "hw").packages["fedora"], (PackageRef("wifi-firmware"),))
        self.assertEqual(catalog.names("hw"), ["wifi-firmware"])
        with self.assertRaisesRegex(ConfigError, "catalog/app/wifi-firmware.yml"):
            catalog.get("wifi-firmware")

    def test_missing_app_names_the_expected_file(self):
        with self.assertRaisesRegex(ConfigError, "catalog/app/ghost.yml"):
            Catalog(self.paths, "gnu").get("ghost")

    def test_source_needs_every_required_key(self):
        with self.assertRaisesRegex(ConfigError, "'version' is required"):
            self.app("a", "source: {git: g, prefix: /opt/a, creates: bin/a}\n")

    def test_a_version_is_its_own_ref_unless_mapped(self):
        app = self.app("a", "source: {git: g, version: v1, versions: {v1: abc123}, prefix: /opt/a, creates: bin/a}\n")
        self.assertEqual(app.source.ref("v1"), "abc123")
        self.assertEqual(app.source.ref("v2"), "v2")
