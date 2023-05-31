import unittest

from engine.input.confirm import confirm


class ConfirmTest(unittest.TestCase):
    def test_accepts_yes_in_both_languages(self):
        for answer in ("y", "Y", "yes", "s", "sí", " si "):
            self.assertTrue(confirm("ok?", ask=lambda question: answer, interactive=lambda: True), answer)

    def test_anything_else_is_a_no(self):
        for answer in ("", "n", "no", "maybe"):
            self.assertFalse(confirm("ok?", ask=lambda question: answer, interactive=lambda: True), answer)

    def test_never_asks_without_a_terminal(self):
        def ask(question):
            raise AssertionError("should not ask")

        self.assertFalse(confirm("ok?", ask=ask, interactive=lambda: False))
