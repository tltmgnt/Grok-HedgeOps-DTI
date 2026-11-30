"""Offline synthetic release and privacy boundary tests."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import offline_release as release


class BoundaryTests(unittest.TestCase):
    def test_no_overwrite_or_symlink_follow(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'release.zip'
            release.write_new(path, b'original')
            with self.assertRaises(FileExistsError):
                release.write_new(path, b'replacement')
            link = Path(tmp) / 'link.zip'
            link.symlink_to(path)
            with self.assertRaises(FileExistsError):
                release.write_new(link, b'replacement')
            self.assertEqual(path.read_bytes(), b'original')

    def test_oversized_archive_rejected_before_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'large.zip'
            path.write_bytes(b'x' * (release.MAX_ARCHIVE + 1))
            with self.assertRaisesRegex(ValueError, 'size limit'):
                release.verify(path, Path('unused'))


@unittest.skipUnless(os.environ.get('MATHOS_CHECKOUT'), 'Set MATHOS_CHECKOUT')
class NativeReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['MATHOS_CHECKOUT'])
        cls.data = release.build(cls.root)

    def test_reproducible_archive_and_manifest(self):
        self.assertEqual(self.data, release.build(self.root))
        with zipfile.ZipFile(io.BytesIO(self.data)) as z:
            self.assertEqual(z.namelist(), sorted(release.NAMES))
            m = json.loads(z.read('manifest.json'))
            self.assertEqual(set(m['files']), set(release.NAMES) - {'manifest.json'})
            for name, entry in m['files'].items():
                content = z.read(name)
                self.assertEqual(entry['bytes'], len(content))
                self.assertEqual(entry['sha256'], hashlib.sha256(content).hexdigest())
            for info in z.infolist():
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
            self.assertEqual(m['launch_disposition'], 'HOLD')
            for key in ('distribution_clearance', 'customer_data_included', 'deployment_authorized'):
                self.assertIs(m[key], False)

    def test_exact_verify_and_modified_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'release.zip'
            path.write_bytes(self.data)
            self.assertTrue(release.verify(path, self.root))
            path.write_bytes(self.data + b'altered')
            self.assertFalse(release.verify(path, self.root))

    def test_extra_customer_file_and_traversal_rejected(self):
        for name in ('customer-private.txt', '../outside.txt', 'review.json'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'release.zip'
                # Construct an altered ZIP without opening it in the verifier.
                with zipfile.ZipFile(path, 'w') as z:
                    z.writestr(name, 'unexpected content')
                self.assertFalse(release.verify(path, self.root))
                self.assertFalse((Path(tmp).parent / 'outside.txt').exists())

    def test_rehashed_modified_manifest_still_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'release.zip'
            with zipfile.ZipFile(io.BytesIO(self.data)) as original:
                entries = {name: original.read(name) for name in original.namelist()}
            entries['README.txt'] = b'False claim of commercial approval'
            m = json.loads(entries['manifest.json'])
            m['files']['README.txt'] = {'bytes': len(entries['README.txt']),
                'sha256': hashlib.sha256(entries['README.txt']).hexdigest()}
            entries['manifest.json'] = release.json_bytes(m)
            with zipfile.ZipFile(path, 'w') as z:
                for name, data in entries.items():
                    z.writestr(name, data)
            self.assertFalse(release.verify(path, self.root))


if __name__ == '__main__':
    unittest.main()
