import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

from engine.cloud import seed


class SeedTest(unittest.TestCase):
    def test_the_guest_script_applies_the_host_and_reports(self):
        script = seed.guest_script("@test-fedora")
        self.assertIn("--host @test-fedora --yes", script)
        self.assertIn("RESULT bootstrap=$bootstrap plan=$plan", script)
        self.assertTrue(script.rstrip().endswith("poweroff"))
        self.assertLess(script.index("dnf -y upgrade"), script.index("bootstrap.py"))

    def test_user_data_embeds_the_script_and_runs_it(self):
        text = seed.user_data("@test-fedora")
        self.assertTrue(text.startswith("#cloud-config\n"))
        self.assertIn("sudo: ALL=(ALL) NOPASSWD:ALL", text)
        self.assertIn(f"ExecStart={seed.SCRIPT}", text)
        for line in seed.guest_script("@test-fedora").splitlines():
            self.assertIn(f"      {line}".rstrip(), text)

    def test_the_user_can_log_in_by_hand(self):
        text = seed.user_data("h")
        self.assertIn("password: tester", text)
        self.assertIn("expire: false", text)

    def test_meta_data_names_the_instance(self):
        self.assertEqual(seed.meta_data("run-1"), "instance-id: run-1\nlocal-hostname: run-1\n")

    def test_the_archive_has_tracked_and_untracked_files_but_not_ignored_ones(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            (repo / ".gitignore").write_text("ignored.txt\n")
            (repo / "tracked.txt").write_text("a")
            (repo / "ignored.txt").write_text("b")
            subprocess.run(["git", "-C", str(repo), "add", "tracked.txt"], check=True)
            (repo / "untracked.txt").write_text("c")

            names = seed.repo_files(repo)
            self.assertEqual(sorted(names), [".gitignore", "tracked.txt", "untracked.txt"])

            archive = Path(folder) / "repo.tar.gz"
            seed.pack_repo(repo, names, archive)
            with tarfile.open(archive) as handle:
                self.assertEqual(sorted(handle.getnames()), sorted(names))
