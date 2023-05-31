#!/usr/bin/env python3

import sys
import unittest
from pathlib import Path

folder_root = Path(__file__).resolve().parent
folder_tests = folder_root / "test" / "task" / "unit"

# The engine and the test utilities are imported by name, so both folders go on the path.
sys.path[:0] = [str(folder_root), str(folder_root / "test")]

suite = unittest.defaultTestLoader.discover(str(folder_tests), pattern="test_*.py")
result = unittest.TextTestRunner(verbosity=1).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
