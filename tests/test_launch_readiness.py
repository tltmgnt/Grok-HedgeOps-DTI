"""Offline release consistency and commercial boundary regression tests."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import launch_readiness as launch


@unittest.skipUnless(os.environ.get('MATHOS_CHECKOUT'), 'Set MATHOS_CHECKOUT')
class LaunchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mathos = Path(os.environ['MATHOS_CHECKOUT'])
        cls.review = launch.review.build(cls.mathos)
        cls.scenario = launch.scope.build(launch.scope.DEFAULT)
        cls.demo = launch.demo.build(cls.mathos) + '\n'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / launch.FILES[0]).write_text(json.dumps(self.review), encoding='utf-8')
        (self.root / launch.FILES[1]).write_text(json.dumps(self.scenario), encoding='utf-8')
        (self.root / launch.FILES[2]).write_bytes(self.demo.encode('utf-8'))

    def test_consistent_bundle_still_holds(self):
        result = launch.audit(self.root, self.mathos)
        r = result['report']
        self.assertEqual(r['artifact_checks'], 'PASS')
        self.assertEqual(r['launch_disposition'], 'HOLD')
        self.assertEqual(len(r['before_pilot']), 8)
        self.assertEqual(len(r['after_approval']), 3)
        self.assertEqual(r['commercial_gates_closed'], 0)
        for key in ('revenue_verified', 'launch_authorized', 'spending_authorized', 'payment_authorized', 'outreach_authorized'):
            self.assertIs(r[key], False)
        self.assertEqual(result, launch.audit(self.root, self.mathos))

    def test_rehashed_false_review(self):
        bad = json.loads(json.dumps(self.review))
        bad['report']['customer_acceptance'] = True
        bad['sha256'] = launch.pilot.digest(bad['report'])
        (self.root / launch.FILES[0]).write_text(json.dumps(bad))
        with self.assertRaisesRegex(ValueError, 'Review packet mismatch'):
            launch.audit(self.root, self.mathos)

    def test_valid_but_different_scenario(self):
        different = launch.scope.build(dict(launch.scope.DEFAULT, price_cents=85000))
        (self.root / launch.FILES[1]).write_text(json.dumps(different))
        with self.assertRaisesRegex(ValueError, 'Default pilot scenario mismatch'):
            launch.audit(self.root, self.mathos)

    def test_modified_demo(self):
        (self.root / launch.FILES[2]).write_text(self.demo.replace('750.00', '850.00'))
        with self.assertRaisesRegex(ValueError, 'Customer demonstration mismatch'):
            launch.audit(self.root, self.mathos)

    def test_missing_artifact(self):
        (self.root / launch.FILES[2]).unlink()
        with self.assertRaises(FileNotFoundError):
            launch.audit(self.root, self.mathos)

    def test_duplicate_json_rejected(self):
        (self.root / launch.FILES[1]).write_text('{"report": {}, "report": {}}')
        with self.assertRaises(ValueError):
            launch.audit(self.root, self.mathos)


if __name__ == '__main__':
    unittest.main()
