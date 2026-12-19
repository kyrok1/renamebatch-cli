import tempfile
import unittest
from pathlib import Path

from renamebatch import build_plan


class PrefixGuardTests(unittest.TestCase):
    def test_prefix_with_separator_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.jpg').write_text('a')
            with self.assertRaises(ValueError):
                build_plan(root, 'nested/trip-')

    def test_empty_directory_returns_empty_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(build_plan(Path(tmp), 'trip-'), [])


if __name__ == '__main__':
    unittest.main()
