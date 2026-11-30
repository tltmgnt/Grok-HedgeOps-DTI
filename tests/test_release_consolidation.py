"""Consolidated release path preserves independent replay and old formats."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import offline_release as release
import launch_readiness as launch
import customer_demo as demo


class InputBoundary(unittest.TestCase):
    def test_reject_invalid_byte_mapping_before_replay(self):
        valid = {name: b'{}' for name in launch.FILES}
        for bad in ({}, dict(valid, extra=b'x'),
                    dict(valid, **{'review.json': '{}'}),
                    dict(valid, **{'review.json': b'x' * (launch.pilot.MAX_BYTES + 1)})):
            with self.subTest(keys=list(bad)), patch.object(demo, 'build_bundle') as rebuild:
                with self.assertRaises(ValueError):
                    launch.audit_bytes(bad, Path('unused'))
                rebuild.assert_not_called()


@unittest.skipUnless(os.environ.get('MATHOS_CHECKOUT'), 'Set MATHOS_CHECKOUT')
class ConsolidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['MATHOS_CHECKOUT'])
        evidence, scenario, page = demo.build_bundle(cls.root)
        cls.raw = {'review.json': release.json_bytes(evidence),
                   'pilot-scenario.json': release.json_bytes(scenario),
                   'customer-demo.html': (page + '\n').encode('utf-8')}

    def test_single_release_has_two_independent_bundle_builds(self):
        with patch.object(demo, 'build_bundle', wraps=demo.build_bundle) as builds:
            release.build(self.root)
            self.assertEqual(builds.call_count, 2)

    def test_second_reconstruction_mismatch_blocks_release(self):
        evidence, scenario, page = demo.build_bundle(self.root)
        altered = copy.deepcopy(evidence)
        altered['report']['customer_acceptance'] = True
        altered['sha256'] = launch.pilot.digest(altered['report'])
        with patch.object(demo, 'build_bundle', side_effect=[(altered, scenario, page), (evidence, scenario, page)]):
            with self.assertRaisesRegex(ValueError, 'Review packet mismatch'):
                release.build(self.root)

    def test_replay_failure_blocks_release(self):
        with patch.object(demo.review, 'replay', return_value=False):
            with self.assertRaisesRegex(ValueError, 'Review replay failed'):
                release.build(self.root)

    def test_file_and_byte_audits_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in self.raw.items():
                (Path(tmp) / name).write_bytes(data)
            self.assertEqual(launch.audit(Path(tmp), self.root), launch.audit_bytes(self.raw, self.root))
        self.assertEqual(launch.audit_bytes(self.raw, self.root)['report']['launch_disposition'], 'HOLD')

    def test_json_format_variation_preserves_semantics_not_fingerprint(self):
        changed = dict(self.raw)
        changed['review.json'] = json.dumps(json.loads(changed['review.json'])).encode()
        base = launch.audit_bytes(self.raw, self.root)
        actual = launch.audit_bytes(changed, self.root)
        self.assertEqual(actual['report']['artifact_checks'], 'PASS')
        self.assertNotEqual(actual['sha256'], base['sha256'])


if __name__ == '__main__':
    unittest.main()
