import tempfile
import unittest
from pathlib import Path

from engine.config.render import render, tokens
from engine.globals.paths import Paths
from engine.resources.base import State
from engine.resources.etc import EtcFileResource
from engine.resources.seed import SeedResource
from tests.helpers.support import FakeSystem


class RenderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.paths = Paths(root=self.folder / "repo", home=self.folder / "home")
        self.src = self.folder / "source"
        self.src.write_text("@HOME@/documents @REPO@/static @USER@")

    def test_the_values_of_the_machine_replace_the_tokens(self):
        content = render(self.src, tokens(self.paths)).decode()
        self.assertIn(f"{self.paths.home.as_posix()}/documents {self.paths.root.as_posix()}/static ", content)
        self.assertNotIn("@", content)

    def test_a_seed_is_written_with_them(self):
        dest = self.folder / "seeded"
        SeedResource(self.src, dest, tokens(self.paths)).apply()
        self.assertEqual(dest.read_bytes(), render(self.src, tokens(self.paths)))

    def test_an_etc_file_is_compared_with_them(self):
        dest = self.folder / "installed"
        resource = EtcFileResource(self.src, dest, FakeSystem(), values=tokens(self.paths))
        dest.write_bytes(self.src.read_bytes())
        self.assertEqual(resource.check().state, State.CHANGE)
        dest.write_bytes(render(self.src, tokens(self.paths)))
        self.assertEqual(resource.check().state, State.OK)
