import copy
import random
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

from tools import tga_adversarial as a
from tga_core import persistence
from test_tga_obligations import fixture


class AdversarialTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.q = {'review':fixture(self.root),'domains':{k:[k] for k in ('A','B','C')},'failure_limit':1,'stress':{}}

    def test_redundancy_and_foreknowledge(self):
        r = a.analyze(self.q,self.root)['report']
        self.assertEqual(r['nominal_joint'],{'minimum_cost':2,'plans':[['C0']]})
        self.assertEqual(r['robust_joint'],{'minimum_cost':5,'plans':[['C0','C1']]})
        self.assertEqual(r['perfect_foreknowledge_worst_cost'],3)
        self.assertEqual(r['plan_scenario_evaluations'],16)
        self.assertFalse(r['current_goal_supported'])
        self.assertFalse(r['obligations_completed'])
        self.assertFalse(r['spending_authorized'])
        self.q['review']['topology']['budget']=5
        r = a.analyze(self.q,self.root)['report']
        self.assertIsNone(r['robust_joint']['minimum_cost'])
        self.assertEqual(r['perfect_foreknowledge_worst_cost'],3)

    def test_correlated_stress_and_geometry(self):
        self.q['stress']={'Both':['B','C']}
        r = a.analyze(self.q,self.root)['report']
        self.assertIsNone(r['robust_joint']['minimum_cost'])
        self.assertIsNone(r['perfect_foreknowledge_worst_cost'])
        p = next(v for v in r['plans'] if v['candidates']==['C0','C1'])
        self.assertEqual(p['geometry_failures'],[4])
        self.assertEqual(p['semantic_failures'],[4])
        self.assertEqual(p['worst_h1_dimension'],1)
        self.q['stress']={}
        self.q['domains']['B']=['Shared']; self.q['domains']['C']=['Shared']
        self.assertIsNone(a.analyze(self.q,self.root)['report']['robust_joint']['minimum_cost'])

    def test_revocation_and_nominal(self):
        q = self.q['review']['review']
        q['events']=[{'claim':'A','evidence_sha256':q['model']['evidence']['A']['sha256'],'known_at':q['asof'],'kind':'REVOKED'}]
        self.q['failure_limit']=0
        r = a.analyze(self.q,self.root)['report']
        self.assertEqual(r['robust_joint'],r['nominal_joint'])
        self.assertEqual(r['robust_joint']['minimum_cost'],3)
        self.q['failure_limit']=1
        self.assertIsNone(a.analyze(self.q,self.root)['report']['robust_joint']['minimum_cost'])

    def test_lineage_domain_requirement(self):
        review = self.q['review']['review']
        review['model']['claims']['B']['state']='established_external'
        review['model']['evidence']['B']=copy.deepcopy(review['model']['evidence']['A'])
        reg = review['register']; reg['claims'][1]['state']='SUPPORTED'
        reg['evidence'].append(dict(reg['evidence'][0],id='B',claim_id='B'))
        review['bindings']['B']=dict(review['bindings']['A'],claim_id='B',evidence_id='B')
        with self.assertRaisesRegex(ValueError,'common failure domain'):
            a.analyze(self.q,self.root)
        self.q['domains']['A'].append('Shared'); self.q['domains']['B'].append('Shared')
        self.assertTrue(a.analyze(self.q,self.root)['report']['scenarios'])

    def test_seeded_reference(self):
        rng = random.Random(4301)
        for _ in range(40):
            q = copy.deepcopy(self.q)
            q['review']['review']['model']['claims']['G']['routes'] = routes = [sorted(rng.sample(['A','B','C'],rng.randint(1,3))) for _ in range(rng.randint(1,3))]
            # Keep all candidate and baseline premises reachable.
            routes.append(['A','B','C'])
            q['domains'] = {k:sorted(rng.sample(['D0','D1','D2'],rng.randint(1,2))) for k in ('A','B','C')}
            q['failure_limit']=rng.randint(0,2)
            q['review']['topology']['budget']=rng.randint(2,9)
            r = a.analyze(q,self.root)['report']
            names = sorted({v for vs in q['domains'].values() for v in vs})
            losses = [{k for k,ds in q['domains'].items() if set(ds)&set(f)} for n in range(q['failure_limit']+1) for f in combinations(names,n)]
            self.assertEqual([set(s['withheld']) for s in r['scenarios']],losses)
            opts = []
            for row in r['plans']:
                acquired = {'B' if c=='C0' else 'C' for c in row['candidates']}
                sem,geo = [],[]
                for i,lost in enumerate(losses):
                    available=({'A'}|acquired)-lost
                    if not any(set(route)<=available for route in routes):
                        sem.append(i)
                    matrix=copy.deepcopy(q['review']['topology']['matrix'])
                    for c,k,edge in [('C0','B',(0,2)),('C1','C',(1,3))]:
                        if c in row['candidates'] and k in available:
                            x,y=edge; matrix[x][y]=matrix[y][x]=100
                    p=persistence.analyze(matrix)['report']
                    if any(b['birth']<=100 and (b['death'] is None or 100<b['death']) for b in p['h1']):
                        geo.append(i)
                self.assertEqual(row['semantic_failures'],sem)
                self.assertEqual(row['geometry_failures'],geo)
                self.assertEqual(row['failed_scenarios'],sorted(set(sem)|set(geo)))
                if not sem and not geo and row['cost']<=q['review']['topology']['budget']-2:
                    opts.append((row['cost'],row['candidates']))
            cost=min((c for c,_ in opts),default=None)
            self.assertEqual(r['robust_joint'],{'minimum_cost':cost,'plans':[p for c,p in opts if c==cost]})

    def test_validation_replay_and_artifact(self):
        original=copy.deepcopy(self.q)
        packet=a.analyze(self.q,self.root)
        self.assertTrue(a.replay(self.q,packet,self.root))
        self.assertEqual(original,self.q)
        packet['report']['execution_authorized']=0
        with self.assertRaises(ValueError):
            a.replay(self.q,packet,self.root)
        for changes in ({'failure_limit':True},{'failure_limit':3},{'domains':{'A':['D']}},{'stress':{'Bad':['G']}},{'stress':{'Bad':['A','A']}}):
            with self.assertRaises(ValueError):
                a.analyze(dict(self.q,**changes),self.root)
        (self.root/'A').write_text('tampered')
        with self.assertRaisesRegex(ValueError,'artifact digest mismatch'):
            a.analyze(self.q,self.root)
