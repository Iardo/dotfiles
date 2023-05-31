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
        self.assertEqual(steps[1], ["git", "clone", bootstrap.URL_REPO, str(Path("/x/dots"))])
        self.assertEqual(steps[2], [sys.executable, str(Path("/x/dots/source/dotfiles-install/main.py")), "apply", "--backup"])

    def test_nothing_is_cloned_when_the_checkout_exists(self):
        steps = bootstrap.build_steps(args("--dest", "/x/dots"), [], repo_exists=True)
        self.assertEqual(steps, [[sys.executable, str(Path("/x/dots/source/dotfiles-install/main.py")), "apply", "--backup"]])

    def test_a_downloaded_folder_is_the_repo_and_needs_no_git(self):
        root = bootstrap.own_folder(bootstrap.__file__)
        self.assertEqual(Path(root), Path(__file__).resolve().parents[4])
        steps = bootstrap.build_steps_windows(args("--local", root), git=None, yaml_exists=True, repo_exists=False)
        self.assertEqual(steps, [[sys.executable, str(Path(root) / "source/dotfiles-install/main.py"), "apply", "--backup"]])

    def test_a_folder_somewhere_else_is_moved_to_its_place(self):
        with tempfile.TemporaryDirectory() as folder:
            source, dest = Path(folder) / "download", Path(folder) / "works" / "dotfiles"
            (source / ".git").mkdir(parents=True)
            (source / ".git" / "object").write_text("x")
            (source / ".git" / "object").chmod(0o444)
            (source / "version").write_text("new")
            dest.mkdir(parents=True)
            (dest / "version").write_text("old")
            parsed = args("--local", str(source), "--dest", str(dest))
            self.assertEqual(bootstrap.misplaced_folder(parsed), source.resolve())
            bootstrap.move_repo(source, dest)
            self.assertEqual((dest / "version").read_text(), "new")
            self.assertTrue((dest / ".git" / "object").is_file())
            self.assertFalse(source.exists())
            self.assertEqual([path.joinpath("version").read_text() for path in dest.parent.glob("dotfiles.bak-*")], ["old"])

    def test_a_folder_in_its_place_is_not_moved_and_the_check_can_be_skipped(self):
        self.assertIsNone(bootstrap.misplaced_folder(args("--local", "/x/dots", "--dest", "/x/dots")))
        self.assertIsNone(bootstrap.misplaced_folder(args("--local", "/y", "--dest", "/x/dots", "--skip-path-check")))

    def test_the_move_is_asked_first_unless_yes_is_given(self):
        source, dest = Path("/x/download"), Path("/x/dots")
        self.assertTrue(bootstrap.confirm_move(source, dest, False, lambda _: "y"))
        self.assertFalse(bootstrap.confirm_move(source, dest, False, lambda _: ""))
        self.assertTrue(bootstrap.confirm_move(source, dest, True, None))

    def test_the_new_window_runs_the_bat_of_the_new_place(self):
        command = bootstrap.command_window(args("--host", "pc"), Path("/x/dots"))
        self.assertEqual(command[:3], ["cmd", "/c", "call"])
        self.assertEqual(command[3:], [str(Path("/x/dots/source/dotfiles-install/bootstrap.win.bat")), "pc", "--dest", str(Path("/x/dots"))])

    def test_a_piped_script_has_no_folder_of_its_own(self):
        self.assertIsNone(bootstrap.own_folder(None))
        self.assertIsNone(bootstrap.own_folder("<stdin>"))

    def test_a_local_checkout_is_used_as_it_is_and_yes_is_passed_on(self):
        steps = bootstrap.build_steps(args("--local", "/mnt/dots", "--yes"), [], repo_exists=False)
        self.assertEqual(steps, [[sys.executable, str(Path("/mnt/dots/source/dotfiles-install/main.py")), "apply", "--backup", "--yes"]])

    def test_a_bare_mac_installs_homebrew_and_makes_the_venv_first(self):
        steps = bootstrap.build_steps_macos(args("--local", "/x/dots"), brew_exists=False, venv_exists=False, repo_exists=False)
        venv = Path(bootstrap.VENV_MACOS).expanduser()
        self.assertEqual(steps[0], ["sudo", "-v"])
        self.assertIn(bootstrap.URL_BREW, steps[1][-1])
        self.assertEqual(steps[2], [sys.executable, "-m", "venv", str(venv)])
        self.assertEqual(steps[3], [str(venv / "bin" / "pip"), "install", "pyyaml"])
        self.assertEqual(steps[4], [str(venv / "bin" / "python"), str(Path("/x/dots/source/dotfiles-install/main.py")), "apply", "--backup"])

    def test_a_ready_mac_only_applies(self):
        steps = bootstrap.build_steps_macos(args("--local", "/x/dots"), brew_exists=True, venv_exists=True, repo_exists=False)
        self.assertEqual(len(steps), 1)

    def test_a_bare_windows_installs_git_and_yaml_clones_and_applies(self):
        steps = bootstrap.build_steps_windows(args("--dest", "/x/dots"), git=None, yaml_exists=False, repo_exists=False)
        self.assertEqual(steps[0][:4], ["winget", "install", "--id", "Git.Git"])
        self.assertEqual(steps[1], [sys.executable, "-m", "pip", "install", "--user", "pyyaml"])
        self.assertEqual(steps[2], [bootstrap.GIT_WINDOWS, "clone", bootstrap.URL_REPO, str(Path("/x/dots"))])
        self.assertEqual(steps[3][-2:], ["apply", "--backup"])

    def test_a_ready_windows_only_applies(self):
        steps = bootstrap.build_steps_windows(args("--local", "/x/dots"), git="git", yaml_exists=True, repo_exists=False)
        self.assertEqual(len(steps), 1)

    def test_reads_the_distribution_from_os_release(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "os-release"
            path.write_text('NAME="Fedora Linux"\nID=fedora\nVERSION_ID=44\n')
            self.assertEqual(bootstrap.read_os_release(str(path))["ID"], "fedora")
