import unittest

from helpers.support import FakeSystem, RepoTestCase

from engine.resources.base import State
from engine.resources.feature import FeatureResource
from engine.resources.font import FontResource
from engine.resources.module import ModuleResource
from engine.system.platform import platform_for


class ModuleTest(RepoTestCase):
    def test_a_module_is_installed_with_its_version(self):
        system = FakeSystem(platform="win")
        module = ModuleResource("posh-git", "1.1.0", self.paths.home / "Modules", system)
        self.assertEqual(module.check().state, State.NEW)
        module.apply()
        self.assertIn("Install-PSResource -Name posh-git -Version 1.1.0", system.commands[0][-1])
        (self.paths.home / "Modules" / "posh-git" / "1.1.0").mkdir(parents=True)
        self.assertEqual(module.check().state, State.OK)


class FontTest(RepoTestCase):
    def test_a_font_is_copied_and_registered(self):
        system = FakeSystem(platform="win")
        source = self.paths.home / "symbols.ttf"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(b"font")
        font = FontResource(source, self.paths.home / "Fonts", system)
        self.assertEqual(font.check().state, State.NEW)
        font.apply()
        self.assertEqual(font.check().state, State.OK)
        self.assertEqual(system.commands[0][:2], ["reg", "add"])
        source.write_bytes(b"new font")
        self.assertEqual(font.check().state, State.CHANGE)
        font.apply()
        self.assertEqual(font.check().state, State.OK)


class FeatureTest(unittest.TestCase):
    def test_features_are_enabled_with_one_permission(self):
        system = FakeSystem(platform="win")
        features = [FeatureResource("First", system), FeatureResource("Second", system)]
        self.assertEqual(features[0].check().state, State.NEW)
        FeatureResource.apply_all(features)
        self.assertEqual(len(system.commands), 1)
        # Quotes are doubled inside the script that asks for the rights.
        self.assertIn("''First'',''Second''", system.commands[0][-1])
        self.assertIn("-Verb RunAs", system.commands[0][-1])

    def test_an_enabled_feature_is_ok(self):
        query = tuple(platform_for("win").feature_query("First"))
        system = FakeSystem(platform="win", answers={query: (0, "1\n")})
        self.assertEqual(FeatureResource("First", system).check().state, State.OK)


if __name__ == "__main__":
    unittest.main()
