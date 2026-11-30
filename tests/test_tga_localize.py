import copy
from itertools import combinations
import random
import unittest

from tga_core import persistence
from tools import tga_localize as l


def fixture(n=4,edges=((0,1),(1,2),(2,3),(0,3)),candidates=((0,2,2),(1,3,3))):
    return {'vertices':[f'V{i}' for i in range(n)],'matrix':[[0 if a==b else 100 if tuple(sorted((a,b))) in edges else 900 for b in range(n)] for a in range(n)],'threshold':100,
            'candidates':[{'id':f'C{i}','edge':[f'V{a}',f'V{b}'],'cost':c,'obligation':f'R{i}'} for i,(a,b,c) in enumerate(candidates)],'budget':10,'used':1,'reserve':1}


class LocalizationTests(unittest.TestCase):
    def test_square_filling(self):
        q = fixture()
        r = l.analyze(q)['report']
        self.assertEqual(r['baseline_h1_dimension'],1)
        self.assertEqual(r['minimum_cost'],2)
        self.assertEqual(r['minimum_cost_plans'],[['C0']])
        cert = r['first_optimum_certificate']
        self.assertEqual(cert['declared_obligations'],['R0'])
        boundary = set()
        for tri in cert['fillings'][0]['triangles']:
            boundary ^= set(combinations(sorted(tri),2))
        self.assertEqual(boundary,{tuple(sorted(e)) for e in r['representatives'][0]['edges']})
        self.assertFalse(r['obligations_completed'])

    def test_new_cycle_not_repair(self):
        q = fixture(edges=((0,1),(1,2),(2,3)),candidates=((0,3,1),(0,2,2)))
        r = l.analyze(q)['report']
        self.assertEqual(r['baseline_h1_dimension'],0)
        self.assertEqual(r['minimum_cost_plans'],[[]])
        self.assertEqual(r['plans'][1]['new_dimension'],1)
        self.assertEqual(r['plans'][1]['killed_original_dimension'],0)

    def test_ties_and_reserve(self):
        q = fixture(candidates=((0,2,2),(1,3,2)))
        self.assertEqual(l.analyze(q)['report']['minimum_cost_plans'],[['C0'],['C1']])
        q['reserve']=8
        self.assertEqual(l.analyze(q)['report']['status'],'NO_FEASIBLE_ZERO_H1_PLAN')

    def test_seeded_exact_target_dimensions(self):
        rng = random.Random(4101)
        for _ in range(40):
            edges = list(combinations(range(6),2)); rng.shuffle(edges)
            chosen = edges[:rng.randint(3,10)]
            cand = [(a,b,rng.randint(1,4)) for a,b in edges[len(chosen):len(chosen)+4]]
            q = fixture(6,chosen,cand)
            r = l.analyze(q)['report']
            valid = []
            for p in r['plans']:
                m = copy.deepcopy(q['matrix'])
                for cid in p['candidates']:
                    a,b,_ = cand[int(cid[1:])]
                    m[a][b]=m[b][a]=200
                h = persistence.analyze(m)['report']['h1']
                want = sum(v['birth']<=200 and (v['death'] is None or 200<v['death']) for v in h)
                surviving = sum(v['birth']<=100 and (v['death'] is None or 200<v['death']) for v in h)
                self.assertEqual(p['remaining_original_dimension'],surviving)
                self.assertEqual(p['killed_original_dimension'],r['baseline_h1_dimension']-surviving)
                self.assertEqual(p['target_h1_dimension'],want)
                self.assertEqual(p['remaining_original_dimension']+p['new_dimension'],want)
                if want==0 and p['within_budget']:
                    valid.append(p)
            best = min((p['cost'] for p in valid),default=None)
            self.assertEqual(r['minimum_cost'],best)
            self.assertEqual(r['minimum_cost_plans'],[p['candidates'] for p in valid if p['cost']==best])

    def test_maximum_candidates(self):
        q = fixture(8,(),[(a,b,1) for a,b in list(combinations(range(8),2))[:8]])
        self.assertEqual(len(l.analyze(q)['report']['plans']),256)

    def test_replay_validation_and_nonmutation(self):
        q = fixture(); original = copy.deepcopy(q)
        p = l.analyze(q)
        self.assertEqual(q,original)
        self.assertTrue(l.replay(q,p))
        p['report']['execution_authorized']=0
        with self.assertRaises(ValueError):
            l.replay(q,p)
        for field,value in [('edge',['V0','V1']),('cost',True),('obligation',''),('id','C1')]:
            bad=copy.deepcopy(q); bad['candidates'][0][field]=value
            with self.assertRaises(ValueError):
                l.analyze(bad)
