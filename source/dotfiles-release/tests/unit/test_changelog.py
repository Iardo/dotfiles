import unittest

from engine.notes import changelog

TEXT = (
    "# Changelog\n\n## [Unreleased]\n\n"
    "## [1.1.0] - 2026-02-01\n\nSecond.\n\n- more\n\n"
    "## [1.0.0] - 2026-01-01\n\nFirst.\n"
)


class ChangelogTest(unittest.TestCase):
    def test_a_section_ends_at_the_next_one(self):
        self.assertEqual(changelog.section(TEXT, "1.1.0"), "Second.\n\n- more")
        self.assertEqual(changelog.section(TEXT, "1.0.0"), "First.")

    def test_a_missing_version_has_no_section(self):
        self.assertIsNone(changelog.section(TEXT, "2.0.0"))

    def test_a_version_is_not_matched_by_prefix(self):
        self.assertIsNone(changelog.section("# Changelog\n\n## [1.10.0] - 2026-01-01\n\nText.\n", "1.1.0"))

    def test_a_stub_does_not_count_as_written(self):
        text = changelog.stub(TEXT, "1.2.0", "2026-03-01")
        self.assertIsNone(changelog.section(text, "1.2.0"))
        self.assertEqual(changelog.section(text, "1.1.0"), "Second.\n\n- more")

    def test_a_stub_goes_under_the_unreleased_section(self):
        text = changelog.stub(TEXT, "1.2.0", "2026-03-01")
        self.assertLess(text.index("## [Unreleased]"), text.index("## [1.2.0] - 2026-03-01"))
        self.assertLess(text.index("## [1.2.0]"), text.index("## [1.1.0]"))

    def test_a_stub_needs_the_unreleased_section(self):
        with self.assertRaises(ValueError):
            changelog.stub("# Changelog\n", "1.2.0", "2026-03-01")
