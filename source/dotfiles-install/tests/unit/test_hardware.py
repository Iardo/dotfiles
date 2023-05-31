from dataclasses import replace

from engine.config.catalog import Catalog
from engine.config.host import Host
from engine.flow.context import Context
from engine.flow.hardware import find_undeclared_firmware, firmware_files
from helpers.support import block, FakeManager, FakeSystem, RepoTestCase

LSMOD = "Module  Size  Used by\niwlwifi 1000 0\nbtusb 100 0\nnothing 1 0\n"


class HardwareTest(RepoTestCase):
    def setUp(self) -> None:
        super().setUp()
        base = self.paths.system_firmware
        self.wifi = self.write(base / "iwlwifi-so-a0.ucode.xz")
        self.bluetooth = self.write(base / "intel" / "ibt-1.sfi.zst")
        self.write(base / "unrelated.bin")
        self.write(self.paths.catalog_for("hw") / "wifi-firmware.yml", block("package:\n  fedora: wifi-firmware\n"))

        answers = {
            ("lsmod",): (0, LSMOD),
            ("modinfo", "-F", "firmware", "iwlwifi"): (0, "iwlwifi-so-*.ucode\n"),
            ("modinfo", "-F", "firmware", "btusb"): (0, "intel/ibt-1.sfi\n"),
        }
        self.manager = FakeManager()
        self.manager.owner_of = {str(self.wifi): "wifi-firmware", str(self.bluetooth): "bluetooth-firmware"}
        host = Host("h", "box", "gnu", "fedora", (), (), {})
        self.context = Context(self.paths, FakeSystem(answers=answers), replace(host, hw=("wifi-firmware",)), Catalog(self.paths, "gnu"), _manager=self.manager)

    def test_only_files_a_loaded_driver_can_ask_for_are_found_with_any_compression(self):
        self.assertEqual(firmware_files(self.context), sorted([str(self.wifi), str(self.bluetooth)]))

    def test_reports_the_owners_the_host_does_not_declare(self):
        self.assertEqual(find_undeclared_firmware(self.context), ["bluetooth-firmware"])

    def test_nothing_is_reported_when_everything_is_declared(self):
        self.write(self.paths.catalog_for("hw") / "bluetooth-firmware.yml", block("package:\n  fedora: bluetooth-firmware\n"))
        self.context.host = replace(self.context.host, hw=("wifi-firmware", "bluetooth-firmware"))
        self.assertEqual(find_undeclared_firmware(self.context), [])
