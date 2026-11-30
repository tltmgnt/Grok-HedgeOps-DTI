import copy
import random
import unittest

from tools import tga_signal as s
from tga_core import persistence


class SignalTests(unittest.TestCase):
    def test_matched_pair(self):
        a,b = s.witness()
        x,y = s.signatures(a),s.signatures(b)
        self.assertEqual(x[0],y[0])
        self.assertNotEqual(x[1],y[1])
        self.assertEqual(persistence.analyze(a['matrix'])['report']['h1'],[])
        self.assertEqual(persistence.analyze(b['matrix'])['report']['h1'],[{'birth':100,'death':900}])

    def test_conditional_information(self):
        r = s.analyze(s.witness())['report']
        w,h = (r['comparisons'][k] for k in ('weighted','richer'))
        self.assertEqual(w['conditional_information_bits'],1.0)
        self.assertEqual(w['h1_collision_groups'],[['G0','G1']])
        self.assertEqual(h['conditional_information_bits'],0.0)
        self.assertEqual(h['baseline']['singleton_rows'],2)
        self.assertFalse(r['empirical_validation_established'])

    def test_negative_control(self):
        rows = s.witness()
        for row in copy.deepcopy(rows):
            row['id'] += 'Copy'
            row['outcome'] = 1-row['outcome']
            rows.append(row)
        r = s.analyze(rows)['report']
        self.assertEqual(r['outcome_entropy_bits'],1.0)
        for v in r['comparisons'].values():
            self.assertEqual(v['conditional_information_bits'],0.0)

    def test_permutation_invariance(self):
        rng = random.Random(3401)
        for row in s.witness():
            expected = s.signatures(row)
            for _ in range(30):
                p = list(range(6)); rng.shuffle(p)
                new = dict(row,matrix=[[row['matrix'][i][j] for j in p] for i in p])
                self.assertEqual(s.signatures(new),expected)

    def test_replay_and_mutation(self):
        rows = s.witness()
        before = copy.deepcopy(rows)
        p = s.analyze(rows)
        self.assertEqual(rows,before)
        self.assertTrue(s.replay(rows,p))
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            s.replay(rows,p)

    def test_invalid(self):
        for key,val in [('id','G1'),('outcome',True),('metadata_ppm',[1]),('matrix',[[0]])]:
            rows = s.witness()
            rows[0][key] = val
            with self.assertRaises(ValueError):
                s.analyze(rows)
        with self.assertRaises(ValueError):
            s.analyze([])
