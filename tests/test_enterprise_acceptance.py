"""Acceptance harness cannot silently skip tests or promote business gates."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import enterprise_acceptance as acceptance


class AcceptanceTests(unittest.TestCase):
    def test_complete_suite(self):
        result = unittest.TestResult()
        result.testsRun = 2
        acceptance.require_pass(result, 2)
        with self.assertRaises(ValueError):
            acceptance.require_pass(result, 3)

    def test_skips_and_expected_failures_are_not_passes(self):
        for field in ('skipped', 'expectedFailures', 'unexpectedSuccesses', 'failures', 'errors'):
            result = unittest.TestResult()
            result.testsRun = 1
            getattr(result, field).append('injected')
            with self.subTest(field=field), self.assertRaises(ValueError):
                acceptance.require_pass(result, 1)

    def test_preparation_frontier_and_no_promotions(self):
        rows = acceptance.preparation()
        self.assertEqual(len(rows), 11)
        self.assertEqual({r['id'] for r in rows if r['next'] == 'MANUAL_EVIDENCE'},
                         {'buyer_problem', 'full_installation', 'rights_and_privacy', 'cost_and_capacity'})
        seen = set()
        for row in rows:
            self.assertEqual(row['state'], 'UNVERIFIED')
            self.assertTrue(set(row['prerequisites']) <= seen)
            seen.add(row['id'])

    def test_bad_archive_prevents_testing_and_report(self):
        with patch.object(acceptance.release, 'verify', return_value=False), patch.object(acceptance, 'run_tests') as run:
            with self.assertRaisesRegex(ValueError, 'release mismatch'):
                acceptance.audit(Path('unused'), Path('unused'), None)
            run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
