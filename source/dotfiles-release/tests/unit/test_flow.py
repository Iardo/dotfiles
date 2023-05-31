import tempfile
import unittest
from pathlib import Path

from engine.globals.paths import Paths
from engine.publish.flow import EXIT_ERROR, EXIT_OK, draft, find_problems
from engine.publish.shell import CommandError


class FakeShell:
    def __init__(self, answers: dict, dry_run: bool = False):
        self.answers = answers
        self.dry_run = dry_run
        self.written = []

    def read(self, command: list) -> str:
        answer = self.answers.get(tuple(command), "")
        if isinstance(answer, Exception):
            raise answer
        return answer

    def write(self, command: list) -> None:
        self.written.append(command)


CLEAN = {
    ("git", "rev-parse", "--abbrev-ref", "HEAD"): "main",
    ("git", "rev-list", "--count", "@{upstream}..HEAD"): "0",
    ("git", "rev-parse", "--verify", "--quiet", "refs/tags/v1.0.0"): "tagobject",
    ("git", "rev-parse", "v1.0.0^{commit}"): "commit",
    ("git", "rev-parse", "HEAD"): "commit",
    ("git", "ls-remote", "--tags", "origin", "refs/tags/v1.0.0"): "tagobject\trefs/tags/v1.0.0",
    ("gh", "release", "view", "v1.0.0", "--repo", "Iardo/dotfiles"): CommandError("release not found"),
}


class FlowTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.paths = Paths(Path(folder.name))
        self.paths.version.write_text("1.0.0\n")
        self.paths.changelog.write_text("# Changelog\n\n## [1.0.0] - 2026-01-01\n\nFirst.\n")

    def test_a_clean_repo_has_no_problems(self):
        self.assertEqual(find_problems(FakeShell(CLEAN), self.paths, "1.0.0"), [])

    def test_every_problem_is_reported(self):
        answers = {
            **CLEAN,
            ("git", "status", "--porcelain"): " M file",
            ("git", "rev-parse", "--abbrev-ref", "HEAD"): "other",
            ("git", "rev-list", "--count", "@{upstream}..HEAD"): "2",
            ("git", "rev-parse", "v1.0.0^{commit}"): "older",
            ("git", "ls-remote", "--tags", "origin", "refs/tags/v1.0.0"): "",
            ("gh", "auth", "status"): CommandError("not logged in"),
            ("gh", "release", "view", "v1.0.0", "--repo", "Iardo/dotfiles"): "v1.0.0",
        }
        self.assertEqual(len(find_problems(FakeShell(answers), self.paths, "1.0.0")), 7)

    def test_a_tag_that_is_not_created_is_a_problem(self):
        answers = {**CLEAN, ("git", "rev-parse", "--verify", "--quiet", "refs/tags/v1.0.0"): CommandError("")}
        problems = find_problems(FakeShell(answers), self.paths, "1.0.0")
        self.assertEqual(len(problems), 1)
        self.assertIn("git tag -a v1.0.0", problems[0])

    def test_a_tag_that_is_not_pushed_is_a_problem(self):
        answers = {**CLEAN, ("git", "ls-remote", "--tags", "origin", "refs/tags/v1.0.0"): ""}
        problems = find_problems(FakeShell(answers), self.paths, "1.0.0")
        self.assertEqual(len(problems), 1)
        self.assertIn("git push origin v1.0.0", problems[0])

    def test_a_version_without_notes_is_a_problem(self):
        self.paths.changelog.write_text("# Changelog\n")
        problems = find_problems(FakeShell(CLEAN), self.paths, "1.0.0")
        self.assertEqual(len(problems), 1)
        self.assertIn("CHANGELOG.md", problems[0])

    def test_nothing_is_written_when_there_are_problems(self):
        shell = FakeShell({**CLEAN, ("git", "status", "--porcelain"): " M file"})
        self.assertEqual(draft(shell, self.paths, True), EXIT_ERROR)
        self.assertEqual(shell.written, [])

    def test_it_builds_and_creates_a_draft_and_never_touches_git(self):
        self.paths.iso.parent.mkdir(parents=True)
        self.paths.iso.write_text("iso")
        shell = FakeShell(CLEAN)
        self.assertEqual(draft(shell, self.paths, True), EXIT_OK)
        self.assertEqual(len(shell.written), 2)
        self.assertEqual(Path(shell.written[0][0]).name[:6], "python")
        release = shell.written[1]
        self.assertEqual(release[:4], ["gh", "release", "create", "v1.0.0"])
        self.assertEqual(release[4], str(self.paths.iso))
        self.assertIn("--draft", release)
        self.assertIn("--verify-tag", release)
        self.assertIn("First.", release[-1])
        self.assertNotIn("git", [command[0] for command in shell.written])

    def test_answering_no_creates_nothing(self):
        self.paths.iso.parent.mkdir(parents=True)
        self.paths.iso.write_text("iso")
        shell = FakeShell(CLEAN)
        self.assertEqual(draft(shell, self.paths, False, ask=lambda _: "n"), EXIT_ERROR)
        self.assertEqual(len(shell.written), 1)
