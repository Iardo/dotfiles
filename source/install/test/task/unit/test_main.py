import unittest
from unittest import mock

import main


class MainTest(unittest.TestCase):
    def test_ctrl_c_ends_with_the_interrupted_code_and_no_traceback(self):
        with mock.patch.object(main, "run", side_effect=KeyboardInterrupt), mock.patch("sys.stderr"):
            self.assertEqual(main.main(["plan"]), main.EXIT_INTERRUPTED)
