"""Optional dependency acceptance tests; separate from the stdlib pinned profile."""
import copy
from random import Random
import unittest

from tools import tga_external_acceptance as ext
from tga_core import calibration, persistence


class ExternalAcceptanceTests(unittest.TestCase):
    def test_full_benchmark(self):
        r = ext.audit()['report']
        self.assertEqual(r['h0_mst_cases'],80)
        self.assertGreater(r['h1_rank_pairs'],80)
        self.assertEqual(r['score_comparisons'],600)
        self.assertFalse(r['independent_reviewer_verified'])
        self.assertEqual(r['release_disposition'],'HOLD')

    def test_h0_and_h1_falsifiers(self):
        matrix = [[0,1,2,1],[1,0,1,2],[2,1,0,1],[1,2,1,0]]
        report = persistence.analyze(matrix)['report']
        self.assertEqual(ext.graph_reference(matrix,report),6)
        for key in ('h0','h1'):
            bad = copy.deepcopy(report)
            bad[key].pop()
            with self.assertRaisesRegex(ValueError,'mismatch'):
                ext.graph_reference(matrix,bad)

    def test_scoring_falsifier(self):
        m = ext.forecast(Random(3101))
        r = calibration.analyze(m)['report']
        self.assertEqual(ext.score_reference(m,r),10)
        for key in ('brier','log_loss_nats'):
            bad = copy.deepcopy(r)
            bad['adaptive'][key] += .001
            with self.assertRaisesRegex(ValueError,'mismatch'):
                ext.score_reference(m,bad)
