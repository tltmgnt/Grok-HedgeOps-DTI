"""Tests of the unified runner boundary, separate from the pinned profiles."""
import hashlib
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
            strong = {expected['a.py']: hashlib.sha256(b'original').hexdigest()}
            self.assertEqual(set(u.stage(source, root / 'out', expected, strong_pins=strong)), {'a.py'})
            self.assertEqual(list((root / 'out').iterdir()), [root / 'out/a.py'])
            (source / 'a.py').write_bytes(b'altered')
            with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
                u.stage(source, root / 'other', expected, strong_pins=strong)

    def test_reviewed_strong_pin_inventory_is_exact(self):
        expected = set(u.MATHOS.values()) | set(u.CANDIDATE.values()) | set(u.HEDGEOPS.values())
        self.assertEqual(len(expected), 38)
        self.assertEqual(set(u.SHA256_PINS), expected)
        for value in u.SHA256_PINS.values():
            self.assertRegex(value, r'^[0-9a-f]{64}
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

    def test_workbench_suite_scope_and_pins(self):
        baseline = u.workbench_suites(False)
        candidate = u.workbench_suites(True)
        self.assertEqual(baseline, {'test_tga_report_types.py': 3, 'test_tga_http.py': 8,
                                    'test_tga_source_trust.py': 6})
        self.assertEqual(candidate, {'test_tga_report_types.py': 3, 'test_tga_http.py': 8})
        for name in baseline:
            self.assertIn('tests/' + name, u.HEDGEOPS)
        self.assertIn('tools/tga_workbench.html', u.HEDGEOPS)

    def test_http_failure_blocks_profile_report(self):
        import json
        def run(root, args, mathos, stream):
            if args[0] == 'tools/enterprise_acceptance.py':
                return json.dumps({'sha256': u.ACCEPTANCE_SHA, 'report': {'scoped_tests_passed': 56}})
            if 'test_tga_http.py' in args:
                raise ValueError('injected HTTP failure')
            return ''
        with patch.object(u, 'stage', return_value={}), patch.object(u, 'run', side_effect=run):
            with self.assertRaisesRegex(ValueError, 'injected HTTP failure'):
                u.profile(Path('unused'), Path('unused'), b'archive', False, io.StringIO())

    def test_bad_archive_stops_before_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'bad.zip'
            archive.write_bytes(b'bad')
            with patch.object(u, 'profile') as profile, self.assertRaisesRegex(ValueError, 'exact synthetic release'):
                u.audit(Path('unused'), Path('unused'), archive, None, io.StringIO())
            profile.assert_not_called()


if __name__ == '__main__':
    unittest.main()
)

    def test_missing_strong_pin_and_simulated_git_identity_collision_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            source.mkdir()
            (source / 'a.py').write_bytes(b'original')
            git_id = u.blob_id(b'original')
            expected = {'a.py': git_id}
            strong = {git_id: hashlib.sha256(b'original').hexdigest()}
            with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
                u.stage(source, root / 'out', expected, strong_pins={})
            (source / 'a.py').write_bytes(b'altered')
            with patch.object(u, 'blob_id', return_value=git_id):
                with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
                    u.stage(source, root / 'collision', expected, strong_pins=strong)
            self.assertFalse((root / 'collision/a.py').exists())

    def test_stage_rejects_inside_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            source.mkdir()
            (source / 'real.py').write_bytes(b'x')
            (source / 'alias.py').symlink_to(source / 'real.py')
            git_id = u.blob_id(b'x')
            with self.assertRaisesRegex(ValueError, 'Invalid source path'):
                u.stage(source, root / 'out', {'alias.py': git_id},
                        strong_pins={git_id: hashlib.sha256(b'x').hexdigest()})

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

    def test_workbench_suite_scope_and_pins(self):
        baseline = u.workbench_suites(False)
        candidate = u.workbench_suites(True)
        self.assertEqual(baseline, {'test_tga_report_types.py': 3, 'test_tga_http.py': 8,
                                    'test_tga_source_trust.py': 6})
        self.assertEqual(candidate, {'test_tga_report_types.py': 3, 'test_tga_http.py': 8})
        for name in baseline:
            self.assertIn('tests/' + name, u.HEDGEOPS)
        self.assertIn('tools/tga_workbench.html', u.HEDGEOPS)

    def test_http_failure_blocks_profile_report(self):
        import json
        def run(root, args, mathos, stream):
            if args[0] == 'tools/enterprise_acceptance.py':
                return json.dumps({'sha256': u.ACCEPTANCE_SHA, 'report': {'scoped_tests_passed': 56}})
            if 'test_tga_http.py' in args:
                raise ValueError('injected HTTP failure')
            return ''
        with patch.object(u, 'stage', return_value={}), patch.object(u, 'run', side_effect=run):
            with self.assertRaisesRegex(ValueError, 'injected HTTP failure'):
                u.profile(Path('unused'), Path('unused'), b'archive', False, io.StringIO())

    def test_bad_archive_stops_before_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'bad.zip'
            archive.write_bytes(b'bad')
            with patch.object(u, 'profile') as profile, self.assertRaisesRegex(ValueError, 'exact synthetic release'):
                u.audit(Path('unused'), Path('unused'), archive, None, io.StringIO())
            profile.assert_not_called()


if __name__ == '__main__':
    unittest.main()
