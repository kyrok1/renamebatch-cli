import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from renamebatch import apply_plan, build_plan, main, render_plan


class BuildPlanTests(unittest.TestCase):
    def test_numbers_files_and_preserves_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'b.jpg').write_text('b')
            (root / 'a.jpg').write_text('a')
            plan = build_plan(root, 'trip-', start=1)
            self.assertEqual(
                [item.target.name for item in plan],
                ['trip-001.jpg', 'trip-002.jpg'],
            )
            self.assertEqual(plan[0].source.name, 'a.jpg')

    def test_width_expands_for_large_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.jpg').write_text('a')
            (root / 'b.jpg').write_text('b')
            plan = build_plan(root, 'x-', start=9)
            self.assertEqual(
                [item.target.name for item in plan],
                ['x-009.jpg', 'x-010.jpg'],
            )

    def test_hidden_files_are_optional(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / '.hidden.jpg').write_text('h')
            (root / 'visible.jpg').write_text('v')
            self.assertEqual(len(build_plan(root, 'p-')), 1)
            self.assertEqual(len(build_plan(root, 'p-', include_hidden=True)), 2)

    def test_existing_target_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'source.jpg').write_text('s')
            (root / 'trip-001.jpg').mkdir()
            with self.assertRaises(ValueError):
                build_plan(root, 'trip-', start=1)

    def test_start_must_be_positive(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                build_plan(Path(tmp), 'p-', start=0)


class ExecutionTests(unittest.TestCase):
    def test_apply_plan_renames_every_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'b.txt').write_text('b')
            (root / 'a.txt').write_text('a')
            plan = build_plan(root, 'item-')
            applied = apply_plan(plan)
            self.assertEqual(applied, 2)
            self.assertEqual(
                sorted(path.name for path in root.iterdir()),
                ['item-001.txt', 'item-002.txt'],
            )

    def test_render_plan_marks_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.txt').write_text('a')
            text = render_plan(build_plan(root, 'n-'))
            self.assertIn('1 rename(s) planned', text)

    def test_main_dry_run_leaves_files_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.txt').write_text('a')
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(root), '--prefix', 'trip-'])
            self.assertEqual(code, 0)
            self.assertIn('planned', buffer.getvalue())
            self.assertTrue((root / 'a.txt').exists())


if __name__ == '__main__':
    unittest.main()
