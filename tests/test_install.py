"""install.py için birim testleri. Çalıştırma: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import install  # noqa: E402


class KitDosyasiTespiti(unittest.TestCase):
    def test_kit_file_is_detected(self):
        self.assertTrue(install.is_kit_file(b"x\n<!-- Made By FALCREB -->\n"))

    def test_user_file_is_not_kit_file(self):
        self.assertFalse(install.is_kit_file(b"# my resume command\n"))


class PythonSurumu(unittest.TestCase):
    def test_python_38_is_rejected(self):
        self.assertFalse(install.python_ok((3, 8, 18)))

    def test_python_39_is_accepted(self):
        self.assertTrue(install.python_ok((3, 9, 0)))


if __name__ == "__main__":
    unittest.main()
