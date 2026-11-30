import itertools
import random
import unittest
from copy import deepcopy

from tga_core.bitset import analyze, replay


def leaf(state='open'):
    return {'state': state, 'routes': []}


def node(*routes):
    return {'state': 'derived', 'routes': [list(r) for r in routes]}


def model(claims, goal='T'):
    return {'schema': 1, 'goal': goal, 'claims': claims}


def scalar_reference(m):
    claims = m['claims']
    leaves = sorted(k for k, n in claims.items() if n['state'] == 'open')
    universe = [frozenset(s) for k in range(len(leaves)+1) for s in itertools.combinations(leaves, k)]
    def holds(key, selected):
        n = claims[key]
        if n['state'] == 'open':
            return key in selected
        if n['state'] == 'established_external':
            return True
        return any(all(holds(d, selected) for d in r) for r in n['routes'])
    good = [s for s in universe if holds(m['goal'], s)]
    bad = [s for s in universe if not holds(m['goal'], set(leaves)-s)]
    def minimal(sets):
        return sorted([sorted(s) for s in sets if not any(t < s for t in sets)], key=lambda s: (len(s), s))
    return minimal(good), minimal(bad)


class BitsetTests(unittest.TestCase):
    def test_shared_dependencies(self):
        m = model({'A': leaf(), 'B': leaf(), 'C': leaf(), 'X': node(['A','B']), 'T': node(['X'], ['A','C'])})
        r = analyze(m)['report']
        self.assertEqual(r['minimal_completion_sets'], [['A','B'], ['A','C']])
        self.assertEqual(r['minimal_blocking_sets'], [['A'], ['B','C']])
        self.assertFalse(r['execution_authorized'])

    def test_closed_and_leaf_goal(self):
        m = model({'A': leaf(), 'E': leaf('established_external'), 'T': node(['A'], ['E'])})
        r = analyze(m)['report']
        self.assertEqual(r['minimal_completion_sets'], [[]])
        self.assertEqual(r['minimal_blocking_sets'], [])
        r = analyze(model({'T': leaf()}))['report']
        self.assertEqual(r['minimal_completion_sets'], [['T']])
        self.assertEqual(r['minimal_blocking_sets'], [['T']])

    def test_sixteen_leaves(self):
        keys = [f'A{i:02}' for i in range(16)]
        m = model({**{k: leaf() for k in keys}, 'T': node(keys)})
        r = analyze(m)['report']
        self.assertEqual(r['assignments_evaluated'], 65536)
        self.assertEqual(r['satisfying_assignments'], 1)
        self.assertEqual(r['minimal_completion_sets'], [keys])
        self.assertEqual(r['minimal_blocking_sets'], [[k] for k in keys])
        m['claims']['T'] = node(*[[k] for k in keys])
        r = analyze(m)['report']
        self.assertEqual(r['satisfying_assignments'], 65535)
        self.assertEqual(r['minimal_blocking_sets'], [keys])

    def test_reference(self):
        rng = random.Random(1401)
        for _ in range(100):
            claims = {f'A{i}': leaf(rng.choice(['open','open','established_external'])) for i in range(rng.randint(1,7))}
            for i in range(rng.randint(1,5)):
                keys = list(claims)
                claims[f'D{i}'] = node(*(rng.sample(keys, rng.randint(1,min(3,len(keys)))) for _ in range(rng.randint(1,3))))
            m = model(claims, list(claims)[-1])
            r = analyze(m)['report']
            self.assertEqual((r['minimal_completion_sets'],r['minimal_blocking_sets']),scalar_reference(m))

    def test_replay(self):
        m = model({'T': leaf()})
        original = deepcopy(m)
        p = analyze(m)
        self.assertEqual(m, original)
        self.assertTrue(replay(m,p))
        p['report']['execution_authorized'] = True
        with self.assertRaises(ValueError):
            replay(m,p)

    def test_invalid_and_bound(self):
        for m in (model({'T': leaf(), 'X': node(['X'])}), model({'T': node(['X'])}), model({'T': node(['T','T'])}), model({'T': leaf('invalid')})):
            with self.assertRaises(ValueError):
                analyze(m)
        keys = [f'A{i}' for i in range(17)]
        with self.assertRaisesRegex(ValueError, 'open-leaf budget'):
            analyze(model({**{k: leaf() for k in keys}, 'T': node(keys)}))
        # A disconnected open leaf is irrelevant, but disconnected cycles are not.
        self.assertEqual(analyze(model({'T': leaf(), **{k: leaf() for k in keys}}))['report']['reachable_open_leaves'], ['T'])


if __name__ == '__main__':
    unittest.main()
