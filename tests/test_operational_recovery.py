"""Finite oracle equivalence and release publication recovery controls."""
import itertools
import os
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import commercial_review as review
import offline_release as release


class OracleEquivalence(unittest.TestCase):
    def test_random_small_route_models(self):
        rng = random.Random(812)
        for _ in range(60):
            leaves = list('abcdef')
            routes = {str(i): set(rng.sample(leaves, rng.randint(1, 6)))
                      for i in range(rng.randint(1, 5))}
            gates = set().union(*routes.values())
            subsets = [set(s) for n in range(len(gates)+1)
                       for s in itertools.combinations(sorted(gates), n)]
            viable = [s for s in subsets if any(r <= s for r in routes.values())]
            blocking = [s for s in subsets if all(r & s for r in routes.values())]
            def minimal(sets):
                return [sorted(s) for s in sets if not any(t < s for t in sets)]
            report = {'minimal_completion_sets': minimal(viable),
                      'minimal_blocking_sets': minimal(blocking),
                      'route_open_obligations': {k: sorted(v) for k,v in routes.items()}}
            self.assertEqual(review.oracle(routes, report)['assignments_checked'], 2**len(gates))

    def test_sixteen_gate_boundary(self):
        gates = {str(i) for i in range(16)}
        report = {'minimal_completion_sets': [sorted(gates)],
                  'minimal_blocking_sets': [[x] for x in sorted(gates)],
                  'route_open_obligations': {'all': sorted(gates)}}
        self.assertEqual(review.oracle({'all': gates}, report)['assignments_checked'], 65536)


class PublicationRecovery(unittest.TestCase):
    def test_failed_fsync_leaves_no_destination_or_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(release.os, 'fsync', side_effect=OSError('injected failure')):
                with self.assertRaises(OSError):
                    release.write_new(root / 'release.zip', b'preview')
            self.assertEqual(list(root.iterdir()), [])

    def test_failed_publish_leaves_no_destination_or_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(release.os, 'link', side_effect=OSError('injected failure')):
                with self.assertRaises(OSError):
                    release.write_new(root / 'release.zip', b'preview')
            self.assertEqual(list(root.iterdir()), [])

    def test_retry_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / 'release.zip'
            release.write_new(dest, b'original')
            with self.assertRaises(FileExistsError):
                release.write_new(dest, b'replacement')
            self.assertEqual(dest.read_bytes(), b'original')
            self.assertEqual(list(root.iterdir()), [dest])

    @unittest.skipUnless(os.environ.get('MATHOS_CHECKOUT'), 'Set MATHOS_CHECKOUT')
    def test_corruption_recovery_to_fresh_path(self):
        mathos = Path(os.environ['MATHOS_CHECKOUT'])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = release.build(mathos)
            damaged = root / 'damaged.zip'
            damaged.write_bytes(expected[:100])
            self.assertFalse(release.verify(damaged, mathos))
            recovered = root / 'recovered.zip'
            release.write_new(recovered, release.build(mathos))
            self.assertTrue(release.verify(recovered, mathos))
            self.assertEqual(recovered.read_bytes(), expected)
            self.assertEqual(damaged.read_bytes(), expected[:100])


if __name__ == '__main__':
    unittest.main()
