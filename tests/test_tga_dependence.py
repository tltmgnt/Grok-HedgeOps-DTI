import copy
import unittest
from datetime import datetime, timedelta, timezone

from tga_core.dependence import analyze, replay
from test_tga_calibration import model, row


class DependenceTests(unittest.TestCase):
    def test_repetition_cap(self):
        m = model()
        groups = {r['id']: 'Same' for r in m['records']}
        r = analyze(m, groups)['report']
        self.assertEqual(r['selected_label_ids'], ['R1'])
        self.assertAlmostEqual(r['naive_model_weights']['A'], 256/257)
        self.assertAlmostEqual(r['capped_model_weights']['A'], .8)
        self.assertEqual(r['excluded_after_cluster_label'], 2)
        self.assertEqual(r['evaluated_records'], 2)
        self.assertEqual(r['effective_n_sensitivity'][-1]['effective_n'], 1)

    def test_duplicate_invariance(self):
        m = model()
        groups = {r['id']: 'Same' for r in m['records']}
        a = analyze(m, groups)['report']
        duplicate = copy.deepcopy(m['records'][0])
        duplicate['id'] = 'Z'
        m['records'].append(duplicate)
        groups['Z'] = 'Same'
        b = analyze(m, groups)['report']
        self.assertEqual(a['capped_model_weights'], b['capped_model_weights'])
        self.assertNotEqual(a['naive_model_weights'], b['naive_model_weights'])

    def test_singleton_equivalence(self):
        m = model()
        r = analyze(m, {x['id']: x['id'] for x in m['records']})['report']
        self.assertEqual(r['naive_model_weights'], r['capped_model_weights'])
        self.assertEqual(r['learning_updates'], 4)
        self.assertEqual(r['effective_n_sensitivity'][-1]['effective_n'], 4)
        self.assertEqual(r['bootstrap']['status'], 'INSUFFICIENT_CLUSTERS')

    def test_bootstrap_and_reference(self):
        m = model()
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        m['asof'] = (start+timedelta(days=30)).isoformat()
        m['records'] = []
        for i in range(12):
            r = row(f'R{i}', 1, 2, 1)
            r['forecast_at'] = (start+timedelta(days=i)).isoformat()
            r['known_at'] = (start+timedelta(days=i+1)).isoformat()
            m['records'].append(r)
        groups = {r['id']: r['id'] for r in m['records']}
        p = analyze(m, groups)
        r = p['report']
        expected = sum((1-(.2+.6*(4**max(0,i-1)/(1+4**max(0,i-1)))))**2 for i in range(12))/12
        self.assertAlmostEqual(r['equal_cluster_metrics']['capped_brier'], expected)
        interval = r['bootstrap']['paired_capped_minus_fixed']['brier']
        self.assertLess(interval[0], interval[1])
        self.assertLessEqual(interval[1], 0)
        self.assertEqual(r['bootstrap']['replicates'], 1000)
        self.assertTrue(replay(m, groups, p))

    def test_unequal_sizes_and_unresolved(self):
        m = model()
        groups = {'R1':'G', 'R2':'G', 'R3':'H', 'R4':'H', 'R5':'U'}
        r = analyze(m, groups)['report']
        self.assertEqual(r['evaluated_clusters'], 2)
        self.assertEqual(r['declared_clusters'], 3)
        self.assertEqual(r['effective_n_sensitivity'][-1]['effective_n'], 2)
        groups['R3'] = 'G'
        r = analyze(m, groups)['report']
        self.assertEqual(r['evaluated_records'], 3)
        self.assertAlmostEqual(r['effective_n_sensitivity'][-1]['effective_n'], 9/5)
        m['records'] = [row('R1',1,None,None)]
        r = analyze(m, {'R1':'G'})['report']
        self.assertIsNone(r['equal_cluster_metrics'])
        self.assertIsNone(r['effective_n_sensitivity'][0]['effective_n'])

    def test_invalid_and_strict_replay(self):
        m = model()
        groups = {r['id']: 'Same' for r in m['records']}
        before = copy.deepcopy(m)
        p = analyze(m, groups)
        self.assertEqual(m, before)
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            replay(m, groups, p)
        for bad in ({}, dict(groups, R1=True), dict(groups, extra='G')):
            with self.assertRaises(ValueError):
                analyze(m, bad)
