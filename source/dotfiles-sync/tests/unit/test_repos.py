import tempfile
import unittest
from pathlib import Path

from engine.sync.repos import find_repos


class FindReposTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.works = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def make_repo(self, relative: str) -> None:
        (self.works / relative / ".git").mkdir(parents=True)

    def test_a_repo_is_a_folder_with_git_and_is_not_searched_inside(self):
        self.make_repo("client/software/app")
        self.make_repo("client/software/app/vendor-copy")
        self.assertEqual(find_repos(self.works), ["client/software/app"])

    def test_pruned_folders_are_not_searched(self):
        self.make_repo("client/app/node_modules/pkg")
        self.make_repo("client/lib")
        self.assertEqual(find_repos(self.works), ["client/lib"])

    def test_skipped_repos_are_left_out(self):
        self.make_repo("client/tpl")
        self.make_repo("client/app")
        self.assertEqual(find_repos(self.works, ("client/tpl",)), ["client/app"])

    def test_repos_with_a_skipped_text_in_their_name_are_left_out(self):
        self.make_repo("client/app--temp")
        self.make_repo("client/app--temp-2")
        self.make_repo("client/app")
        self.assertEqual(find_repos(self.works, skipped_names=("--temp",)), ["client/app"])

    def test_nothing_under_a_folder_named_underscore_is_a_project(self):
        self.make_repo("client/software/_/old-lib")
        self.make_repo("client/software/lib")
        self.assertEqual(find_repos(self.works), ["client/software/lib"])
