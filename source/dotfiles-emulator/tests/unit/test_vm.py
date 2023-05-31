import sys
import unittest
from pathlib import Path

from engine.result.verdict import Verdict, read_verdict
import tempfile

from engine.vm import qemu
from engine.vm.runs import kept_disk


class VmTest(unittest.TestCase):
    def test_the_command_boots_the_overlay_with_the_seed_and_a_serial_file(self):
        command = qemu.build_command(Path("/x/disk.qcow2"), Path("/x/seed.iso"), Path("/x/console.log"), 3072, 4)
        self.assertEqual(command[0], "qemu-system-x86_64")
        self.assertIn(f"file={Path('/x/disk.qcow2')},if=virtio,format=qcow2", command)
        self.assertIn(str(Path("/x/seed.iso")), command)
        self.assertIn(f"file:{Path('/x/console.log')}", command)
        self.assertNotIn("-no-reboot", command)
        self.assertEqual(command[command.index("-m") + 1], "3072")

    def test_show_opens_a_window_and_the_default_does_not(self):
        args = (Path("/x/d"), Path("/x/s"), Path("/x/c"), 1024, 2)
        self.assertEqual(qemu.build_command(*args)[qemu.build_command(*args).index("-display") + 1], "none")
        shown = qemu.build_command(*args, show=True)
        self.assertEqual(shown[shown.index("-display") + 1], "gtk,zoom-to-fit=on")

    def test_entering_a_kept_disk_has_a_window_and_no_seed(self):
        command = qemu.build_enter_command(Path("/x/disk.qcow2"), 2048, 2)
        self.assertIn(f"file={Path('/x/disk.qcow2')},if=virtio,format=qcow2", command)
        self.assertNotIn("-cdrom", command)
        self.assertEqual(command[command.index("-display") + 1], "gtk,zoom-to-fit=on")

    def test_the_newest_run_with_a_disk_is_the_one_to_enter(self):
        with tempfile.TemporaryDirectory() as folder:
            runs = Path(folder)
            self.assertIsNone(kept_disk(runs))
            for name in ("20260101-000000", "20260102-000000", "20260103-000000"):
                (runs / name).mkdir()
            (runs / "20260101-000000" / "disk.qcow2").write_text("a")
            (runs / "20260102-000000" / "disk.qcow2").write_text("b")
            self.assertEqual(kept_disk(runs), runs / "20260102-000000" / "disk.qcow2")
            self.assertEqual(kept_disk(runs, "20260101-000000"), runs / "20260101-000000" / "disk.qcow2")
            self.assertIsNone(kept_disk(runs, "20260103-000000"))

    def test_a_machine_that_outlives_the_timeout_is_reported(self):
        self.assertTrue(qemu.run([sys.executable, "-c", ""], timeout=5))
        self.assertFalse(qemu.run([sys.executable, "-c", "import time; time.sleep(5)"], timeout=1))


class VerdictTest(unittest.TestCase):
    def test_reads_the_last_result_line(self):
        console = "boot\nRESULT bootstrap=1 plan=1\nmore\nRESULT bootstrap=0 plan=0\n"
        self.assertEqual(read_verdict(console), Verdict(0, 0))

    def test_no_result_means_the_machine_never_reported(self):
        self.assertIsNone(read_verdict("booting...\n"))

    def test_only_two_zeros_pass(self):
        self.assertTrue(Verdict(0, 0).passed)
        self.assertFalse(Verdict(0, 1).passed)
        self.assertFalse(Verdict(2, 0).passed)
        self.assertEqual(Verdict(0, 1).summary(), "bootstrap ok, plan differs, exit 1")


class InstallCommandTest(unittest.TestCase):
    def test_the_installer_is_a_cd_only_while_it_installs(self):
        with_cd = qemu.build_install_command(Path("/x/d.qcow2"), Path("/x/vars.fd"), Path("/x/c.log"), 4096, 4, False, Path("/x/i.iso"))
        without = qemu.build_install_command(Path("/x/d.qcow2"), Path("/x/vars.fd"), Path("/x/c.log"), 4096, 4, False, None)
        self.assertIn(f"file={Path('/x/i.iso')},media=cdrom,readonly=on", with_cd)
        self.assertFalse(any("cdrom" in item for item in without))

    def test_the_machine_boots_with_uefi_and_its_own_variables(self):
        command = qemu.build_install_command(Path("/x/d.qcow2"), Path("/x/vars.fd"), Path("/x/c.log"), 4096, 4, False, None)
        self.assertIn(f"if=pflash,format=raw,file={Path('/x/vars.fd')}", command)
        self.assertIn(f"if=pflash,format=raw,readonly=on,file={qemu.FIRMWARE_CODE}", command)


class StopOnRebootTest(unittest.TestCase):
    def test_the_installer_phase_can_stop_the_machine_when_it_would_reboot(self):
        args = (Path("/x/d.qcow2"), Path("/x/vars.fd"), Path("/x/c.log"), 4096, 4, True, Path("/x/i.iso"))
        self.assertIn("-no-reboot", qemu.build_install_command(*args, stop_on_reboot=True))
        self.assertNotIn("-no-reboot", qemu.build_install_command(*args))
