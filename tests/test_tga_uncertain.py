import copy
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import tga_uncertain as u
from test_tga_obligations import fixture


class UncertainTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.q = {'adversarial':{'review':fixture(self.root),'domains':{k:[k] for k in ('A','B','C')},'failure_limit':1,'stress':{}},
                  'probes':{'ProbeC':{'premise':'C','cost':1}},'error_limit':2}

    def test_cost_sensitivity(self):
        r = u.analyze(self.q,self.root)['report']
        self.assertEqual([v['worst_cost'] for v in r['sensitivity']],[4,5,5])
        self.assertEqual(r['fixed_worst_cost'],5)
        self.assertEqual(r['perfect_foreknowledge_lower_bound'],3)
        self.assertGreater(r['robust_policy']['terminal_paths_checked'],4)
        self.assertFalse(r['current_goal_supported'])
        self.assertFalse(r['obligations_completed'])

    def test_budget_and_impossibility(self):
        self.q['adversarial']['review']['topology']['budget']=6
        r=u.analyze(self.q,self.root)['report']
        self.assertEqual([v['worst_cost'] for v in r['sensitivity']],[4,None,None])
        self.assertIsNone(r['robust_policy']['tree'])
        self.q['adversarial']['stress']={'Both':['B','C']}
        self.assertEqual([v['worst_cost'] for v in u.analyze(self.q,self.root)['report']['sensitivity']],[None,None,None])

    def test_redundant_probes(self):
        actions=[('A','acquire',10,1),('B','acquire',10,2)]+[(f'P{i}','probe',1,1) for i in range(3)]
        success={0:0,1:1,2:2,3:3}
        self.assertEqual(u.solve(actions,success,2,20,0)['worst_cost'],11)
        r=u.solve(actions,success,2,20,1)
        self.assertEqual(r['worst_cost'],13)
        self.assertGreater(r['terminal_paths_checked'],2)
        self.assertEqual(u.solve(actions,success,2,20,2)['worst_cost'],20)

    def test_exhaustive_reference(self):
        rng=random.Random(4501)
        for _ in range(100):
            worlds=rng.randint(1,4); n=rng.randint(1,3)
            actions=[(f'A{i}','acquire' if i<n else 'probe',rng.randint(1,4),rng.randrange(1<<worlds)) for i in range(n+1)]
            success={i:rng.randrange(1<<worlds) for i in range(1<<n)}
            budget=rng.randint(0,10); limit=rng.randint(0,2)
            def ref(used,belief,left):
                mask=sum(1<<j for j in used if j<n)
                if all(success[mask]>>i&1 for i,e in belief):
                    return 0
                vals=[]
                for j,(_,_,cost,obs) in enumerate(actions):
                    if j in used or cost>left:
                        continue
                    partitions=[]
                    for yes in (False,True):
                        part={(i,e+int(bool(obs>>i&1)!=yes)) for i,e in belief}
                        partitions.append({(i,e) for i,e in part if e<=limit})
                    children=[ref(used|{j},part,left-cost) for part in partitions if part]
                    if all(v is not None for v in children):
                        vals.append(cost+max(children))
                return min(vals,default=None)
            self.assertEqual(u.solve(actions,success,worlds,budget,limit)['worst_cost'],ref(set(),{(i,0) for i in range(worlds)},budget))

    def test_replay_and_validation(self):
        before=copy.deepcopy(self.q)
        packet=u.analyze(self.q,self.root)
        self.assertTrue(u.replay(self.q,packet,self.root))
        self.assertEqual(before,self.q)
        packet['report']['execution_authorized']=0
        with self.assertRaises(ValueError):
            u.replay(self.q,packet,self.root)
        for limit in (True,-1,3):
            with self.assertRaises(ValueError):
                u.analyze(dict(self.q,error_limit=limit),self.root)
        with self.assertRaises(ValueError):
            u.analyze(dict(self.q,probes={'C0':{'premise':'C','cost':1}}),self.root)
        (self.root/'A').write_text('tampered')
        with self.assertRaisesRegex(ValueError,'artifact digest mismatch'):
            u.analyze(self.q,self.root)

    def test_limit_and_zero_action(self):
        with patch.object(u,'MAX_STATES',1),self.assertRaisesRegex(ValueError,'state limit'):
            u.analyze(self.q,self.root)
        self.assertEqual(u.solve([],{0:3},2,0,2)['terminal_paths_checked'],2)
        self.assertIsNone(u.solve([],{0:1},2,0,2)['worst_cost'])
