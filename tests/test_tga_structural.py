import itertools
import random
import unittest
from copy import deepcopy

from tga_core.structural import analyze, replay


def parity(n):
    names = [chr(65+i) for i in range(n)]
    return {'schema': 'tga-structural/1', 'domains': dict.fromkeys(names, 2),
            'constraints': [{'scope': names, 'allowed': [list(x) for x in itertools.product(range(2), repeat=n) if sum(x) % 2 == 0]}]}


class StructuralTests(unittest.TestCase):
    def test_parity(self):
        for n in range(2, 8):
            report = analyze(parity(n))['report']
            self.assertEqual(report['minimum_exact_order'], n)
            self.assertEqual([r['projection_gap'] for r in report['orders']], [2**(n-1)]*(n-1)+[0])
            self.assertEqual(len(report['exclusion_witnesses']), 2**(n-1))

    def test_relational_chain(self):
        model = parity(3)
        model['constraints'] = [{'scope': ['A', 'B'], 'allowed': [[0, 0], [1, 1]]},
                                {'scope': ['B', 'C'], 'allowed': [[0, 0], [1, 1]]}]
        r = analyze(model)['report']
        self.assertEqual(r['feasible_count'], 2)
        self.assertEqual(r['minimum_exact_order'], 2)
        self.assertEqual(r['minimum_local_order'], 2)
        model['constraints'].append({'scope': ['A', 'C'], 'allowed': [[0, 1], [1, 0]]})
        r = analyze(model)['report']
        self.assertEqual(r['feasible_count'], 0)
        self.assertEqual(r['minimum_exact_order'], 1)
        self.assertEqual(r['minimum_local_order'], 2)

    def test_unconstrained_and_multivalued(self):
        m = {'schema': 'tga-structural/1', 'domains': {'Z': 3, 'A': 2}, 'constraints': []}
        self.assertEqual(analyze(m)['report']['feasible_count'], 6)
        m['constraints'] = [{'scope': ['Z', 'A'], 'allowed': [[2, 1], [1, 0]]}]
        r = analyze(m)['report']
        self.assertEqual(r['variables'], ['A', 'Z'])
        self.assertEqual(r['feasible_count'], 2)
        self.assertEqual(r['minimum_exact_order'], 2)

    def test_reference_and_witnesses(self):
        rng = random.Random(1201)
        for _ in range(60):
            n = rng.randint(1, 4)
            names = list('ABCD'[:n])
            constraints = []
            for _ in range(rng.randint(0, 5)):
                scope = rng.sample(names, rng.randint(1, n))
                allowed = [list(x) for x in itertools.product(range(2), repeat=len(scope)) if rng.random() < .65]
                constraints.append({'scope': scope, 'allowed': allowed})
            m = {'schema': 'tga-structural/1', 'domains': dict.fromkeys(names, 2), 'constraints': constraints}
            r = analyze(m)['report']
            universe = list(itertools.product(range(2), repeat=n))
            def ok(x, k):
                return all(list(x[names.index(v)] for v in c['scope']) in c['allowed'] for c in constraints if len(c['scope']) <= k)
            f = [x for x in universe if ok(x, n)]
            self.assertEqual(r['feasible_count'], len(f))
            first = {}
            for k in range(1, n+1):
                recovered = [x for x in universe if all(any(all(x[i] == y[i] for i in s) for y in f) for s in itertools.combinations(range(n), k))]
                self.assertEqual(r['orders'][k-1]['projection_recovered'], len(recovered))
                self.assertEqual(r['orders'][k-1]['local_recovered'], sum(ok(x, k) for x in universe))
                for x in universe:
                    if x not in recovered:
                        first.setdefault(x, k)
            self.assertEqual(len(r['exclusion_witnesses']), len(first))
            for w in r['exclusion_witnesses']:
                x = tuple(w['assignment'])
                s = [names.index(v) for v in w['scope']]
                self.assertEqual(w['first_exclusion_order'], first[x])
                self.assertEqual(len(s), first[x])
                self.assertFalse(any(all(x[i] == y[i] for i in s) for y in f))

    def test_replay_and_tampering(self):
        m = parity(3)
        original = deepcopy(m)
        p = analyze(m)
        self.assertEqual(m, original)
        self.assertTrue(replay(m, p))
        p['report']['minimum_exact_order'] = 1
        with self.assertRaises(ValueError):
            replay(m, p)

    def test_invalid_and_budget(self):
        for mutation in (lambda m: m['domains'].update(A=True),
                         lambda m: m['domains'].update(dict.fromkeys('ABCDEFG', 16)),
                         lambda m: m['constraints'][0].update(scope=['A','A']),
                         lambda m: m['constraints'][0].update(allowed=[[True,0,0]]),
                         lambda m: m['constraints'][0]['allowed'].append([0,0,0])):
            m = parity(3)
            mutation(m)
            with self.assertRaises(ValueError):
                analyze(m)


if __name__ == '__main__':
    unittest.main()
