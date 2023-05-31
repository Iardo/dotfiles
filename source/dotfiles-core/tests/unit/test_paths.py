import unittest

from core import paths


class TestPaths(unittest.TestCase):
    def test_repo_is_the_root(self):
        self.assertTrue((paths.REPO / "version").is_file())

    def test_folders_of_a_module(self):
        self.assertEqual(paths.module(paths.REPO, "image"), paths.REPO / "source" / "dotfiles-image")
        self.assertEqual(paths.cache(paths.REPO, "image"), paths.REPO / ".cache" / "image")
