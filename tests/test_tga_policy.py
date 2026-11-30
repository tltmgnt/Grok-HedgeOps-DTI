import copy
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import tga_policy as p
from test_tga_obligations import fixture


class PolicyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.q = {'adversarial':{'review':fixture(self.root),'domains':{k:[k] for k in ('A','B','C')},'failure_limit':1,'stress':{}},
                  'probes':{'ProbeC':{'premise':'C','cost':1}}}

    def test_cost_and_paths(self):
        r = p.analyze(self.q,self.root)['report']
        self.assertEqual((r['perfect_foreknowledge_lower_bound'],r['fixed_worst_cost'],r['acquisition_only']['worst_cost'],r['adaptive']['worst_cost']),(3,5,5,4))
        self.assertEqual(r['adaptive']['tree']['action'],'ProbeC')
        self.assertEqual([v['cost'] for v in r['adaptive']['scenario_paths']],[4,4,4,3])
        self.assertFalse(r['current_goal_supported'])
        self.assertFalse(r['obligations_completed'])

    def test_budget_and_no_probe(self):
        self.q['adversarial']['review']['topology']['budget']=6
        r=p.analyze(self.q,self.root)['report']
        self.assertIsNone(r['fixed_worst_cost'])
        self.assertEqual(r['adaptive']['worst_cost'],4)
        self.assertIsNone(p.analyze(dict(self.q,probes={}),self.root)['report']['adaptive']['worst_cost'])
        self.q['adversarial']['review']['topology']['budget']=5
        self.assertEqual(p.analyze(self.q,self.root)['report']['status'],'NO_FEASIBLE_POLICY')

    def test_correlated_impossibility(self):
        self.q['adversarial']['stress']={'Both':['B','C']}
        r=p.analyze(self.q,self.root)['report']
        self.assertIsNone(r['perfect_foreknowledge_lower_bound'])
        self.assertIsNone(r['adaptive']['tree'])
        self.assertEqual(r['adaptive']['scenario_paths'],[])

    def test_exhaustive_small_policy_reference(self):
        rng=random.Random(4401)
        for _ in range(100):
            worlds=rng.randint(1,4)
            n=rng.randint(1,3)
            actions=[(f'A{i}','acquire' if i<n else 'probe',rng.randint(1,4),rng.randrange(1<<worlds)) for i in range(n+1)]
            success={i:rng.randrange(1<<worlds) for i in range(1<<n)}
            budget=rng.randint(0,10)
            # Exhaustive recursive policy trees using sets and no memoization;
            # arbitrary success tables include nonmonotone geometry.
            def ref(used,belief,left):
                mask=sum(1<<j for j in used if j<n)
                if all(success[mask]>>i&1 for i in belief):
                    return 0
                values=[]
                for j,(_,_,cost,observed) in enumerate(actions):
                    if j in used or cost>left:
                        continue
                    partitions=[{i for i in belief if bool(observed>>i&1)==flag} for flag in (False,True)]
                    children=[ref(used|{j},part,left-cost) for part in partitions if part]
                    if all(v is not None for v in children):
                        values.append(cost+max(children))
                return min(values,default=None)
            self.assertEqual(p.solve(actions,success,worlds,budget)['worst_cost'],ref(set(),set(range(worlds)),budget))

    def test_validation_and_replay(self):
        before=copy.deepcopy(self.q)
        packet=p.analyze(self.q,self.root)
        self.assertTrue(p.replay(self.q,packet,self.root))
        self.assertEqual(self.q,before)
        packet['report']['execution_authorized']=0
        with self.assertRaises(ValueError):
            p.replay(self.q,packet,self.root)
        for probes in ({'C0':{'premise':'C','cost':1}},{'P':{'premise':'G','cost':1}},{'P':{'premise':'C','cost':True}}):
            with self.assertRaises(ValueError):
                p.analyze(dict(self.q,probes=probes),self.root)
        (self.root/'A').write_text('tampered')
        with self.assertRaisesRegex(ValueError,'artifact digest mismatch'):
            p.analyze(self.q,self.root)

    def test_state_bound_and_zero_action(self):
        with patch.object(p,'MAX_STATES',1),self.assertRaisesRegex(ValueError,'state limit'):
            p.analyze(self.q,self.root)
        r=p.solve([], {0:3},2,0)
        self.assertEqual(r['worst_cost'],0)
        self.assertEqual(r['tree']['terminal'],'JOINT_CONDITION_MET')
        self.assertIsNone(p.solve([], {0:1},2,0)['worst_cost'])
