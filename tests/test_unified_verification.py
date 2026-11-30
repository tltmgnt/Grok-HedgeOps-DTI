"""Tests of the unified runner boundary, separate from the pinned profiles."""
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import unified_verification as u


class UnifiedTests(unittest.TestCase):
    def test_candidate_changes_only_two_files(self):
        self.assertEqual(set(u.MATHOS), set(u.CANDIDATE))
        self.assertEqual({k for k in u.MATHOS if u.MATHOS[k] != u.CANDIDATE[k]},
                         {'mathos/tga_theorem.py', 'tests/test_tga_theorem.py'})

    def test_stage_allowlist_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            source.mkdir()
            (source / 'a.py').write_bytes(b'original')
            (source / 'extra.py').write_bytes(b'unapproved')
            expected = {'a.py': u.blob_id(b'original')}
            self.assertEqual(set(u.stage(source, root / 'out', expected)), {'a.py'})
            self.assertEqual(list((root / 'out').iterdir()), [root / 'out/a.py'])
            (source / 'a.py').write_bytes(b'altered')
            with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
                u.stage(source, root / 'other', expected)

    def test_stage_rejects_outside_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'outside').write_bytes(b'x')
            (root / 'source').mkdir()
            (root / 'source/a.py').symlink_to(root / 'outside')
            with self.assertRaisesRegex(ValueError, 'Invalid source path'):
                u.stage(root / 'source', root / 'out', {'a.py': u.blob_id(b'x')})

    def test_skipped_or_missing_suite_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'tests').mkdir()
            (root / 'tests/test_fixture.py').write_text('import unittest\nclass T(unittest.TestCase):\n @unittest.skip("fixture")\n def test_one(self): pass\n')
            for pattern in ('test_fixture.py', 'test_missing.py'):
                with self.assertRaisesRegex(ValueError, 'subprocess failed'):
                    u.run(root, ['-c', u.TEST_SCRIPT, pattern, '1'], root, io.StringIO())

    def test_bad_archive_stops_before_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'bad.zip'
            archive.write_bytes(b'bad')
            with patch.object(u, 'profile') as profile, self.assertRaisesRegex(ValueError, 'exact synthetic release'):
                u.audit(Path('unused'), Path('unused'), archive, None, io.StringIO())
            profile.assert_not_called()


if __name__ == '__main__':
    unittest.main()
