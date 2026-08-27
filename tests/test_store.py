import tempfile
import unittest
from pathlib import Path

from renamebatch import Rename
from store import list_batches, record_batch


class JournalTests(unittest.TestCase):
    def test_record_and_list_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / 'journal.sqlite3'
            plan = [Rename(root / 'a.jpg', root / 'trip-001.jpg')]
            batch_id = record_batch(db_path, root, 'trip-', 1, plan, True)
            self.assertGreater(batch_id, 0)
            rows = list_batches(db_path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['prefix'], 'trip-')
            self.assertEqual(rows[0]['operation_count'], 1)
            self.assertEqual(rows[0]['applied'], 1)

    def test_preview_batch_is_recorded_as_not_applied(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / 'journal.sqlite3'
            plan = [Rename(root / 'b.jpg', root / 'trip-001.jpg')]
            record_batch(db_path, root, 'trip-', 1, plan, False)
            rows = list_batches(db_path, limit=5)
            self.assertEqual(rows[0]['applied'], 0)


if __name__ == '__main__':
    unittest.main()
