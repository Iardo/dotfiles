import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

from engine.build import efi, iso


class BuildTest(unittest.TestCase):
    def test_the_command_adds_the_kickstart_and_the_media_folder(self):
        command = iso.build_command(Path("ks.cfg"), Path("media"), Path("in.iso"), Path("out.iso"), unattended=False)
        self.assertEqual(command, ["mkksiso", "--skip-mkefiboot", "--ks", "ks.cfg", "-a", "media", "in.iso", "out.iso"])

    def test_the_unattended_command_shortens_the_menu_and_opens_the_serial_line(self):
        command = iso.build_command(Path("ks.cfg"), Path("media"), Path("in.iso"), Path("out.iso"), unattended=True)
        self.assertIn(iso.CMDLINE_UNATTENDED, command)
        self.assertIn("set timeout=1", command)

    def test_the_media_folder_holds_the_tree_and_the_first_boot_files(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, work = Path(temp, "repo"), Path(temp, "work")
            repo.mkdir()
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            (repo / "kept.txt").write_text("a")
            (repo / ".gitignore").write_text("ignored.txt\n")
            (repo / "ignored.txt").write_text("b")
            folder = iso.stage_media(work, repo, Path(__file__).resolve().parents[3] / "files")
            with tarfile.open(folder / "tree.tar.gz") as archive:
                names = archive.getnames()
            self.assertIn("kept.txt", names)
            self.assertNotIn("ignored.txt", names)
            for name in iso.FILES_FIRSTBOOT:
                self.assertTrue((folder / name).is_file())


class EfiTest(unittest.TestCase):
    def test_the_second_gpt_partition_is_found_in_the_report(self):
        report = "GPT start and size :   1  64  2350388\nGPT start and size :   2  2350452  26480\n"
        self.assertEqual(efi.find_partition(report), (2350452, 26480))

    def test_a_report_without_it_is_refused(self):
        with self.assertRaises(RuntimeError):
            efi.find_partition("GPT start and size :   1  64  10\n")
