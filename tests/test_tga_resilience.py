import copy
from itertools import combinations
import random
import unittest

from tools import tga_resilience as r
from test_tga_counterfactual import request as base_request


def request():
    review = base_request()['review']
    m = review['model']
    for k in ('D','E'):
        m['claims'][k] = {'state':'open','routes':[]}
    m['claims']['T']['routes'] = [['A'],['B'],['D'],['E']]
    return {'review':review, 'domains':{'A':['Shared'],'B':['Shared'],'D':['Other'],'E':['Other']},
            'improvements':{'D':2,'E':3}, 'failure_limit':1, 'budget':4,'used':0,'reserve':1}


class ResilienceTests(unittest.TestCase):
    def test_shared_failure_and_minimum(self):
        q = request()
        before = copy.deepcopy(q)
        p = r.analyze(q)
        out = p['report']
        self.assertEqual(out['minimal_disruptive_domains'], [['Shared']])
        self.assertEqual(out['minimum_cost'], 2)
        self.assertEqual(out['minimum_cost_plans'], [['D']])
        self.assertEqual(out['evaluations'],12)
        self.assertEqual(q,before)
        self.assertTrue(r.replay(q,p))

    def test_ties_and_no_feasible(self):
        q = request()
        q['improvements']['E'] = 2
        self.assertEqual(r.analyze(q)['report']['minimum_cost_plans'], [['D'],['E']])
        q['failure_limit'] = 2
        self.assertEqual(r.analyze(q)['report']['status'], 'NO_FEASIBLE_RESILIENT_PLAN')
        q['failure_limit'] = 1
        q['reserve'] = 3
        self.assertIsNone(r.analyze(q)['report']['minimum_cost'])

    def test_overlap_and_already_resilient(self):
        q = request()
        q['domains']['B'] = ['Other']
        self.assertEqual(r.analyze(q)['report']['minimum_cost_plans'], [[]])
        q['domains']['B'] = ['Other','Shared']
        self.assertEqual(r.analyze(q)['report']['minimum_cost_plans'], [['D']])
        q['domains']['D'] = ['Other','Shared']
        self.assertEqual(r.analyze(q)['report']['minimum_cost_plans'], [['E']])

    def test_reference(self):
        rng = random.Random(2901)
        for _ in range(60):
            q = request()
            leaves = ['A','B','D','E']
            routes = [rng.sample(leaves,rng.randint(1,4)) for _ in range(rng.randint(1,6))]
            q['review']['model']['claims']['T']['routes'] = routes
            q['domains'] = {k:rng.sample(['X','Y','Z'],rng.randint(1,2)) for k in leaves}
            q['failure_limit'] = rng.randint(1,2)
            q['budget'] = rng.randint(1,6)
            domain_names = sorted(set().union(*map(set,q['domains'].values())))
            failures = [set(f) for n in range(q['failure_limit']+1) for f in combinations(domain_names,n)]
            expected = []
            for plan in ((),('D',),('E',),('D','E')):
                cost = sum(q['improvements'][k] for k in plan)
                ok = all(any(all(k in {'A','B',*plan} and not f.intersection(q['domains'][k]) for k in route) for route in routes) for f in failures)
                if ok and cost <= q['budget']-q['reserve']:
                    expected.append((cost,list(plan)))
            out = r.analyze(q)['report']
            best = min((c for c,_ in expected),default=None)
            self.assertEqual(out['minimum_cost'],best)
            self.assertEqual(out['minimum_cost_plans'],[p for c,p in expected if c==best])

    def test_invalid_and_alias(self):
        for key,value in [('failure_limit',True),('reserve',5),('improvements',{'A':1}),('domains',{}),('budget',False)]:
            q = request()
            q[key] = value
            with self.assertRaises(ValueError):
                r.analyze(q)
        q = request()
        q['domains']['D'] = ['Other','Other']
        with self.assertRaises(ValueError):
            r.analyze(q)
        q = request()
        p = r.analyze(q)
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            r.replay(q,p)

    def test_baseline_blocked(self):
        q = request()
        q['review']['model']['claims']['T']['routes'] = [['D'],['E']]
        out = r.analyze(q)['report']
        self.assertIsNone(out['minimal_disruptive_domains'])
        self.assertIsNone(out['minimum_cost'])
        self.assertIs(out['mandatory_obligations_waived'],False)

    def test_tect_revalidation(self):
        import test_tga_provenance as fixture
        f = fixture.ProvenanceTests('test_native_and_replay')
        f.setUp()
        self.addCleanup(f.doCleanups)
        q = {'review':{'mode':'tect','model':f.model,'events':[],'asof':fixture.NOW,
                       'register':f.reg,'bindings':f.bind,'resources':None},
             'domains':{'A':['X'],'B':['Y'],'C':['Z']}, 'improvements':{},
             'failure_limit':2,'budget':0,'used':0,'reserve':0}
        p = r.analyze(q,f.root)
        self.assertEqual(p['report']['minimal_disruptive_domains'], [['X','Z'],['Y','Z']])
        self.assertTrue(r.replay(q,p,f.root))
        (f.root/'A').write_text('tampered',encoding='utf-8')
        with self.assertRaises(ValueError):
            r.replay(q,p,f.root)

    def test_maximum_enumeration(self):
        q = request()
        m = q['review']['model']
        leaves = [f'P{i}' for i in range(8)]
        for k in leaves:
            m['claims'][k] = {'state':'open','routes':[]}
        m['claims']['T']['routes'] = [[k] for k in leaves]
        q['improvements'] = {k:1 for k in leaves}
        q['domains'] = {k:[f'F{i}'] for i,k in enumerate(leaves)} | {'A':['F0'],'B':['F0']}
        q['failure_limit'] = 2
        out = r.analyze(q)['report']
        self.assertEqual(out['evaluations'],256*37)
        self.assertEqual(out['minimum_cost'],3)
        self.assertEqual(len(out['minimum_cost_plans']),56)
