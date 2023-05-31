import tempfile
import unittest
from pathlib import Path

from engine.version import semver


class SemverTest(unittest.TestCase):
    def test_a_version_has_three_numbers(self):
        self.assertEqual(semver.parse("1.2.3\n"), semver.Version(1, 2, 3))

    def test_anything_else_is_refused(self):
        for text in ("1.2", "v1.2.3", "1.2.3-rc1", "01.2.3", ""):
            with self.assertRaises(ValueError, msg=text):
                semver.parse(text)

    def test_bumping_resets_the_parts_after_it(self):
        version = semver.Version(1, 2, 3)
        self.assertEqual(semver.bump(version, "major"), semver.Version(2, 0, 0))
        self.assertEqual(semver.bump(version, "minor"), semver.Version(1, 3, 0))
        self.assertEqual(semver.bump(version, "patch"), semver.Version(1, 2, 4))

    def test_the_file_round_trips(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "version"
            semver.write(path, semver.Version(1, 0, 0))
            self.assertEqual(path.read_text(), "1.0.0\n")
            self.assertEqual(semver.read(path), semver.Version(1, 0, 0))
