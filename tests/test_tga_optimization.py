import copy
import random
import unittest
from tga_core.optimization import plan, replay


def v(cost, time, calls=0):
    return dict(cost_microunits=cost, minutes=time, calls=calls)


class ResourceTests(unittest.TestCase):
    def setUp(self):
        self.routes = [['A'], ['B'], ['C']]
        self.tasks = {'A': v(2, 8), 'B': v(8, 2), 'C': v(9, 9), 'R': v(1, 1)}
        self.args = (self.routes, self.tasks, ['R'], v(12, 12), v(1, 1), v(1, 1))

    def test_frontier_and_mandatory(self):
        r = plan(*self.args)['report']
        self.assertEqual([p['tasks'] for p in r['pareto_frontier']], [['A', 'R'], ['B', 'R']])
        self.assertEqual(r['common_feasible_tasks'], ['R'])
        self.assertEqual(r['task_review_order'][0]['task'], 'R')
        self.assertFalse(r['spending_authorized'])

    def test_budget_and_reserve(self):
        r = plan(*self.args[:3], v(2, 2), v(1, 1), v(1, 1))['report']
        self.assertEqual(r['status'], 'NO_FEASIBLE_PLAN')
        self.assertEqual(r['pareto_frontier'], [])
        with self.assertRaises(ValueError):
            plan(*self.args[:3], v(1, 1), v(1, 1), v(1, 1))

    def test_dedup_and_closed_goal(self):
        r = plan([[], ['R']], {'R': v(1, 1)}, ['R'], v(1, 1), v(0, 0), v(0, 0))['report']
        self.assertEqual(len(r['routes']), 1)
        self.assertEqual(r['pareto_frontier'][0]['totals'], v(1, 1))
        r = plan([[]], {}, [], v(0, 0), v(0, 0), v(0, 0))['report']
        self.assertEqual(r['pareto_frontier'][0]['tasks'], [])

    def test_replay_and_tampering(self):
        original = copy.deepcopy(self.args)
        p = plan(*self.args)
        self.assertEqual(self.args, original)
        self.assertTrue(replay(*self.args, p))
        p['report']['spending_authorized'] = True
        with self.assertRaises(ValueError):
            replay(*self.args, p)

    def test_invalid_estimates_and_routes(self):
        for value in (-1, True, 1.5, None):
            tasks = copy.deepcopy(self.tasks)
            tasks['A']['minutes'] = value
            with self.assertRaises(ValueError):
                plan(self.routes, tasks, *self.args[2:])
        for routes in ([], [['A', 'A']], [['unknown']]):
            with self.assertRaises(ValueError):
                plan(routes, *self.args[1:])
        with self.assertRaises(ValueError):
            plan(self.routes, {}, *self.args[2:])

    def test_reference(self):
        rng = random.Random(1301)
        for _ in range(80):
            keys = list('ABCD')
            tasks = {k: v(rng.randrange(8), rng.randrange(8), rng.randrange(3)) for k in keys}
            routes = [[k] for k in keys] + [['A', 'B'], ['C', 'D']]
            limit = v(rng.randrange(12), rng.randrange(12), rng.randrange(5))
            report = plan(routes, tasks, [], limit, v(0, 0), v(0, 0))['report']
            vectors = {tuple(r): tuple(sum(tasks[k][u] for k in r) for u in limit) for r in routes}
            valid = {r: a for r, a in vectors.items() if all(x <= y for x, y in zip(a, limit.values()))}
            expected = {r for r, a in valid.items() if not any(b != a and all(x <= y for x, y in zip(b, a)) for b in valid.values())}
            self.assertEqual({tuple(r['tasks']) for r in report['pareto_frontier']}, expected)


if __name__ == '__main__':
    unittest.main()
