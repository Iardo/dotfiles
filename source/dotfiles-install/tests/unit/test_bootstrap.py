import sys
import tempfile
import unittest
from pathlib import Path

import bootstrap


def args(*values):
    return bootstrap.parse_args(list(values))


class BootstrapTest(unittest.TestCase):
    def test_only_the_missing_packages_are_installed(self):
        self.assertEqual(bootstrap.missing_packages(["git"]), ["python3-pyyaml"])
        self.assertEqual(bootstrap.missing_packages(["git", "python3-pyyaml"]), [])

    def test_a_bare_machine_installs_clones_and_applies(self):
        steps = bootstrap.build_steps(args("--dest", "/x/dots"), ["git", "python3-pyyaml"], repo_exists=False)
        self.assertEqual(steps[0], ["sudo", "dnf", "install", "-y", "git", "python3-pyyaml"])
        self.assertEqual(steps[1], ["git", "clone", bootstrap.URL_REPO, "/x/dots"])
        self.assertEqual(steps[2], [sys.executable, "/x/dots/source/dotfiles-install/main.py", "apply", "--backup"])

    def test_nothing_is_cloned_when_the_checkout_exists(self):
        steps = bootstrap.build_steps(args("--dest", "/x/dots"), [], repo_exists=True)
        self.assertEqual(steps, [[sys.executable, "/x/dots/source/dotfiles-install/main.py", "apply", "--backup"]])

    def test_a_local_checkout_is_used_as_it_is_and_yes_is_passed_on(self):
        steps = bootstrap.build_steps(args("--local", "/mnt/dots", "--yes"), [], repo_exists=False)
        self.assertEqual(steps, [[sys.executable, "/mnt/dots/source/dotfiles-install/main.py", "apply", "--backup", "--yes"]])

    def test_reads_the_distribution_from_os_release(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "os-release"
            path.write_text('NAME="Fedora Linux"\nID=fedora\nVERSION_ID=44\n')
            self.assertEqual(bootstrap.read_os_release(str(path))["ID"], "fedora")
