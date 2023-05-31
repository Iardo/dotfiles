import json
import tempfile
import unittest
from pathlib import Path

from engine.globals.errors import ConfigError
from engine.resources.base import State
from engine.resources.merge import MergeResource


class MergeTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        shared = self.write("shared.json", '// mode\n{\n  "a": "//{"\n}\n')
        override = self.write("override.json", '{\n  "b": 2 // last\n}\n')
        self.resource = MergeResource(shared, override, self.folder / "out" / "settings.json")

    def write(self, name, text):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_keys_of_both_files_end_up_in_the_generated_one(self):
        self.assertIs(self.resource.check().state, State.NEW)
        self.resource.apply()
        text = self.resource.dest.read_text(encoding="utf-8")
        body = "".join(line.split(" // ")[0] for line in text.splitlines() if not line.startswith("//"))
        self.assertEqual(json.loads(body), {"a": "//{", "b": 2})
        self.assertIs(self.resource.check().state, State.OK)

    def test_a_source_change_is_applied(self):
        self.resource.apply()
        self.write("override.json", '{"b": 3}')
        self.assertIs(self.resource.check().state, State.CHANGE)

    def test_an_edited_file_is_kept_until_backup(self):
        self.resource.apply()
        with self.resource.dest.open("a", encoding="utf-8") as file:
            file.write("// edited\n")
        check = self.resource.check()
        self.assertIs(check.state, State.CONFLICT)
        self.assertFalse(self.resource.pending(check))
        self.resource.backup = True
        self.resource.apply()
        self.assertEqual(len(list(self.resource.dest.parent.glob("*.bak-*"))), 1)

    def test_a_key_cannot_be_in_both_files(self):
        self.write("override.json", '{"a": 1}')
        with self.assertRaises(ConfigError):
            self.resource.apply()


if __name__ == "__main__":
    unittest.main()
