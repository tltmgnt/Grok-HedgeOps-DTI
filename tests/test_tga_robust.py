import copy
from itertools import product
from math import log2
import random
import unittest

from tga_core.robust import analyze, replay


def scenarios(penalty=100):
    result = {}
    for name, pair in [('AB', (0, 1)), ('AC', (0, 2)), ('BC', (1, 2))]:
        result[name] = {'schema': 'tga-information/1', 'actions': dict.fromkeys('ABC', 1),
                        'worlds': [{'weight': 1, 'target': f'T{bits[pair[0]]^bits[pair[1]]}',
                                    'outcomes': {a: f'X{v}' for a,v in zip('ABC', bits)}}
                                   for bits in product(range(2), repeat=3)],
                        'observations': {}, 'budget': 3, 'used': 0, 'reserve': 1,
                        'penalty_millibits_per_unit': penalty, 'horizon': 2}
    return result


def reference(models):
    # Enumerate shared policy trees, independently compute entropy from terminal partitions.
    m = next(iter(models.values()))
    remaining = m['budget']-m['used']-m['reserve']
    available = sorted(set(m['actions'])-set(m['observations']))
    def entropy(ws):
        total = sum(w['weight'] for w in ws)
        counts = {t: sum(w['weight'] for w in ws if w['target']==t) for t in {w['target'] for w in ws}}
        return -sum(c/total*log2(c/total) for c in counts.values())
    best = 0.0
    for a in available:
        if m['actions'][a] > remaining:
            continue
        options = [None]+[b for b in available if b!=a and m['horizon']==2 and m['actions'][a]+m['actions'][b]<=remaining]
        for pair in product(options, repeat=2):
            scores = []
            for model in models.values():
                ws = [w for w in model['worlds'] if all(w['outcomes'][k]==v for k,v in model['observations'].items())]
                total = sum(w['weight'] for w in ws)
                groups = {}
                cost = 0.0
                for w in ws:
                    outcome = w['outcomes'][a]
                    b = pair[int(outcome[1:])]
                    key = (outcome, w['outcomes'][b] if b else None)
                    groups.setdefault(key, []).append(w)
                    cost += w['weight']/total*(m['actions'][a]+(m['actions'][b] if b else 0))
                gain = entropy(ws)-sum(sum(w['weight'] for w in g)/total*entropy(g) for g in groups.values())
                scores.append(gain-cost*m['penalty_millibits_per_unit']/1000)
            best = max(best, min(scores))
    return best


class RobustTests(unittest.TestCase):
    def test_shared_policy_not_clairvoyant(self):
        models = scenarios()
        del models['AC']
        r = analyze(models)['report']
        self.assertAlmostEqual(r['policy']['worst_net_bits'], .3)
        self.assertTrue(r['individual_first_action_disagreement'])
        self.assertTrue(all(abs(v-.8)<1e-12 for v in r['individual_optimal_net_bits'].values()))
        self.assertNotEqual(*r['policy']['second_actions'].values())

    def test_robust_stop(self):
        r = analyze(scenarios())['report']
        self.assertEqual(r['status'], 'STOP_OPTIONAL_RESEARCH')
        models = scenarios(300)
        del models['AC']
        self.assertEqual(analyze(models)['report']['status'], 'STOP_OPTIONAL_RESEARCH')
        self.assertTrue(all(v>0 for v in r['individual_optimal_net_bits'].values()))
        self.assertIs(r['mandatory_obligations_waived'], False)

    def test_reference(self):
        rng = random.Random(2301)
        for _ in range(48):
            models = scenarios(rng.randrange(401))
            for m in models.values():
                for w in m['worlds']:
                    w['weight'] = rng.randrange(1, 10)
                m['horizon'] = 1 if _%2 else 2
            self.assertAlmostEqual(analyze(models)['report']['policy']['worst_net_bits'], reference(models))

    def test_budget_and_observations(self):
        models = scenarios()
        for m in models.values():
            m['observations'] = {'A':'X0'}
            m['used'] = 1
        self.assertEqual(analyze(models)['report']['status'], 'STOP_OPTIONAL_RESEARCH')
        for m in models.values():
            m['reserve'] = 2
        self.assertIsNone(analyze(models)['report']['policy']['action'])

    def test_invalid(self):
        m = scenarios()
        m['AB']['budget'] += 1
        with self.assertRaisesRegex(ValueError, 'share'):
            analyze(m)
        m = scenarios()
        for w in m['AB']['worlds']:
            w['outcomes']['A'] = 'Impossible'
        for model in m.values():
            model['observations'] = {'A':'X0'}
        with self.assertRaisesRegex(ValueError, 'zero modeled'):
            analyze(m)
        with self.assertRaises(ValueError):
            analyze({})

    def test_replay(self):
        m = scenarios()
        before = copy.deepcopy(m)
        p = analyze(m)
        self.assertEqual(m, before)
        self.assertTrue(replay(m,p))
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            replay(m,p)
