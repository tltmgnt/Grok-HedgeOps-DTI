import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import tga_candidate_verify as verify

ROOT = Path(__file__).resolve().parents[1]


class CandidateVerificationTests(unittest.TestCase):
    def test_scoped_profile(self):
        packet = verify.audit(ROOT, stream=io.StringIO())
        report = packet['report']
        self.assertEqual(report['scoped_tests_passed'], 59)
        self.assertEqual(len(report['source_sha256']), 20)
        self.assertEqual(report['native_comparison']['status'], 'NOT_RUN')
        self.assertEqual(report['release_disposition'], 'HOLD')
        self.assertIs(report['full_repository_verified'], False)
        self.assertEqual(packet['sha256'], verify.sha(verify.canonical(report)))
        self.assertEqual(packet, verify.audit(ROOT, stream=io.StringIO()))

    def test_wrong_pin_and_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'file'
            p.write_bytes(b'a')
            with self.assertRaisesRegex(ValueError, 'fingerprint'):
                verify.checked(p, '0'*40)
            with patch.object(verify, 'MAX_FILE', 0):
                with self.assertRaisesRegex(ValueError, 'size'):
                    verify.checked(p, '0'*40)

    def test_staging_rejects_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            source.mkdir()
            outside = root / 'outside'
            outside.write_bytes(b'a')
            (source / 'escape').symlink_to(outside)
            pin = hashlib.sha1(b'blob 1\0a').hexdigest()
            with patch.object(verify, 'PINS', {'escape': pin}):
                with self.assertRaisesRegex(ValueError, 'Invalid source path'):
                    verify.stage(source, root / 'dest')

    def test_native_pin_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'engine.py'
            p.write_text('raise AssertionError("must not execute")')
            with self.assertRaisesRegex(ValueError, 'fingerprint'):
                verify.audit(ROOT, p, stream=io.StringIO())


if __name__ == '__main__':
    unittest.main()
