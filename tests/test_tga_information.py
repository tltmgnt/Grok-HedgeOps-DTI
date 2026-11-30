import copy
from itertools import product
from math import log2
import random
import unittest

from tga_core.information import analyze, replay


def xor():
    return {'schema': 'tga-information/1', 'actions': {'A': 1, 'B': 1, 'Copy': 1},
            'worlds': [{'weight': 1, 'target': f'T{a^b}',
                        'outcomes': {'A': f'X{a}', 'B': f'X{b}', 'Copy': f'X{a}'}}
                       for a, b in product(range(2), repeat=2)],
            'observations': {}, 'budget': 3, 'used': 0, 'reserve': 1,
            'penalty_millibits_per_unit': 100, 'horizon': 2}


class InformationTests(unittest.TestCase):
    def test_synergy(self):
        m = xor()
        r = analyze(m)['report']
        self.assertEqual(r['policy']['action'], 'A')
        self.assertAlmostEqual(r['policy']['immediate_gain_bits'], 0)
        self.assertAlmostEqual(r['policy']['expected_gain_bits'], 1)
        self.assertAlmostEqual(r['policy']['net_bits'], .8)
        self.assertTrue(all(b['next']['action'] == 'B' for b in r['policy']['branches'].values()))
        m['horizon'] = 1
        self.assertEqual(analyze(m)['report']['status'], 'STOP_OPTIONAL_RESEARCH')

    def test_conditioning_and_redundancy(self):
        m = xor()
        m['observations'] = {'A': 'X0'}
        m['used'] = 1
        r = analyze(m)['report']
        self.assertEqual(r['policy']['action'], 'B')
        self.assertAlmostEqual(next(c for c in r['candidates'] if c['action'] == 'Copy')['immediate_gain_bits'], 0)
        m['observations']['B'] = 'X1'
        self.assertEqual(analyze(m)['report']['status'], 'STOP_OPTIONAL_RESEARCH')

    def test_budget_and_penalty(self):
        m = xor()
        m['reserve'] = 2
        self.assertEqual(analyze(m)['report']['status'], 'STOP_OPTIONAL_RESEARCH')
        m['reserve'] = 4
        with self.assertRaises(ValueError):
            analyze(m)
        m = xor()
        m['penalty_millibits_per_unit'] = 600
        self.assertEqual(analyze(m)['report']['status'], 'STOP_OPTIONAL_RESEARCH')

    def test_reference(self):
        rng = random.Random(2201)
        for _ in range(60):
            m = xor()
            m['horizon'] = 1
            m['penalty_millibits_per_unit'] = 0
            for w in m['worlds']:
                w['weight'] = rng.randint(1, 10)
                w['target'] = f'T{rng.randrange(2)}'
            r = analyze(m)['report']
            total = sum(w['weight'] for w in m['worlds'])
            for row in r['candidates']:
                a = row['action']
                joint = {(t, x): sum(w['weight'] for w in m['worlds'] if w['target']==t and w['outcomes'][a]==x)/total
                         for t, x in product(('T0','T1'), ('X0','X1'))}
                mi = sum(p*log2(p/(sum(joint[t,y] for y in ('X0','X1'))*sum(joint[u,x] for u in ('T0','T1'))))
                         for (t,x), p in joint.items() if p)
                self.assertAlmostEqual(row['immediate_gain_bits'], mi)

    def test_invalid(self):
        for key, value in [('horizon', True), ('budget', -1), ('observations', {'A':'Impossible'}), ('actions', {'A': 0}), ('worlds', [])]:
            m = xor()
            m[key] = value
            with self.assertRaises(ValueError):
                analyze(m)
        m = xor()
        m['worlds'][0]['weight'] = True
        with self.assertRaises(ValueError):
            analyze(m)

    def test_replay_and_flags(self):
        m = xor()
        before = copy.deepcopy(m)
        p = analyze(m)
        self.assertEqual(m, before)
        self.assertTrue(replay(m,p))
        self.assertIs(p['report']['mandatory_obligations_waived'], False)
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            replay(m,p)
