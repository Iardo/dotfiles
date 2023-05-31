import os
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path

from engine.image import windows as image
from engine.vm import windows as vm
from engine.config.host import host_platform
from engine.result.verdict import read_verdict
from engine.windows import answers, guest

NAMESPACE = "{urn:schemas-microsoft-com:unattend}"


class IsoTest(unittest.TestCase):
    def test_downloads_once_and_reuses_the_file(self):
        downloads = []

        def fetch_file(url, dest):
            downloads.append(url)
            dest.write_bytes(b"iso")

        with tempfile.TemporaryDirectory() as folder:
            first = image.ensure_iso(Path(folder), fetch_file)
            second = image.ensure_iso(Path(folder), fetch_file)
        self.assertEqual((first, downloads), (second, [image.URL_ISO]))

    def test_a_failed_download_does_not_leave_an_iso(self):
        def fetch_file(url, dest):
            dest.write_bytes(b"half")
            raise RuntimeError("cut")

        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(RuntimeError):
                image.ensure_iso(Path(folder), fetch_file)
            self.assertFalse((Path(folder) / image.NAME_ISO).exists())


class AnswerFileTest(unittest.TestCase):
    def test_it_is_valid_xml_with_the_three_passes(self):
        root = ElementTree.fromstring(answers.answer_file())
        passes = [settings.get("pass") for settings in root.findall(f"{NAMESPACE}settings")]
        self.assertEqual(passes, ["windowsPE", "specialize", "oobeSystem"])

    def test_the_first_session_reports_and_powers_off(self):
        root = ElementTree.fromstring(answers.answer_file())
        commands = [line.text for line in root.iter(f"{NAMESPACE}CommandLine")]
        self.assertIn(f"cmd /c echo {answers.READY} > COM1", commands)
        self.assertTrue(commands[-1].startswith("shutdown /s"))


class WindowsVmTest(unittest.TestCase):
    def command(self):
        paths = [Path("/x") / name for name in ("disk", "vars", "console", "tpm", "monitor")]
        return vm.build_windows_command(*paths, 6144, 4, False, [Path("/x/setup.iso"), Path("/x/answers.iso")])

    def test_it_has_secure_boot_and_a_tpm(self):
        command = self.command()
        self.assertIn(f"if=pflash,format=qcow2,readonly=on,file={vm.FIRMWARE_CODE_SECURE}", command)
        self.assertIn("tpm-crb,tpmdev=tpm0", command)

    def test_each_cd_has_its_own_port_and_the_disk_is_sata(self):
        command = self.command()
        for device in ("ide-hd,drive=disk,bus=ide.0", "ide-cd,drive=cd0,bus=ide.1", "ide-cd,drive=cd1,bus=ide.2"):
            self.assertIn(device, command)
        self.assertFalse(any("virtio" in item for item in command))


class GuestTest(unittest.TestCase):
    def test_the_base_runs_the_script_of_the_cd_at_logon(self):
        root = ElementTree.fromstring(answers.answer_file())
        commands = [line.text for line in root.iter(f"{NAMESPACE}CommandLine")]
        self.assertTrue(any(answers.KEY_RUN in command and answers.SCRIPT_RUN in command for command in commands))

    def test_it_applies_the_host_and_reports(self):
        script = guest.guest_script("@test-windows")
        self.assertIn('bootstrap.win.bat" @test-windows --yes <nul', script)
        self.assertIn("echo RESULT bootstrap=%BOOTSTRAP% plan=%PLAN% > COM1", script)
        self.assertEqual(script.count("\n"), script.count("\r\n"))

    def test_it_starts_from_the_downloads_folder_and_waits_for_the_new_window(self):
        script = guest.guest_script("@test-windows")
        self.assertIn(r'call "%DOWNLOAD%\source\dotfiles-install\bootstrap.win.bat"', script)
        self.assertIn(guest.SCRIPT_WAIT, script)
        self.assertNotIn("@CODE_NOT_RUN@", guest.wait_script())

    def test_a_moved_folder_means_waiting_for_the_new_window_whatever_the_first_code_is(self):
        script = guest.guest_script("@test-windows")
        self.assertIn('bootstrap.py" goto plan', script)
        self.assertNotIn("if not %BOOTSTRAP%", script)

    def test_a_command_that_never_ran_is_not_a_success(self):
        lines = guest.guest_script("@test-windows").split("\r\n")
        for code in ("set BOOTSTRAP=%errorlevel%", "set PLAN=%errorlevel%"):
            self.assertEqual(lines[lines.index(code) - 2], f"cmd /c exit {guest.CODE_NOT_RUN}")

    def test_a_negative_exit_code_is_a_failure(self):
        verdict = read_verdict("RESULT bootstrap=-1978335189 plan=0")
        self.assertFalse(verdict.passed)


class BaseAgeTest(unittest.TestCase):
    def test_the_base_is_made_again_before_the_evaluation_ends(self):
        day = 24 * 60 * 60
        with tempfile.TemporaryDirectory() as folder:
            disk = Path(folder) / "disk.qcow2"
            self.assertTrue(vm.base_expired(disk, 0))
            disk.write_bytes(b"")
            os.utime(disk, (0, 0))
            self.assertFalse(vm.base_expired(disk, 79 * day))
            self.assertTrue(vm.base_expired(disk, 80 * day))


class HostTest(unittest.TestCase):
    def test_the_platform_can_come_from_the_extended_host(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (("parent", "platform: win\n"), ("child", "extends: parent\n")):
                manifest = Path(folder) / "host" / name / "manifest.yml"
                manifest.parent.mkdir(parents=True)
                manifest.write_text(text)
            self.assertEqual(host_platform(Path(folder), "child"), "win")
            self.assertEqual(host_platform(Path(folder), "missing"), "")
