import copy
from itertools import combinations
import random
import unittest

from tools import tga_counterfactual as cf
import test_tga_dynamic as dynamic_fixture
import test_tga_provenance as fixture


def request():
    f = dynamic_fixture.DynamicTests()
    f.setUp()
    return {'review': {'mode':'metadata','model':f.model,'events':[], 'asof':f.after,'resources':None}, 'withhold':['A','B']}


class CounterfactualTests(unittest.TestCase):
    def test_alternatives_and_joint_cut(self):
        q = request()
        original = copy.deepcopy(q)
        p = cf.analyze(q)
        r = p['report']
        self.assertEqual(r['minimal_goal_disrupting_sets'], [['A','B']])
        self.assertEqual([s['goal_supported'] for s in r['scenarios']], [True,True,True,False])
        self.assertEqual(r['scenarios'][-1]['minimal_completion_sets'], [['A'],['B']])
        self.assertEqual(r['scenarios'][-1]['minimal_blocking_sets'], [['A','B']])
        self.assertEqual(r['scenarios'][1]['newly_unsupported'], ['A','C'])
        self.assertEqual(q, original)
        self.assertTrue(cf.replay(q,p))

    def test_baseline_blocked_and_shared_bottleneck(self):
        q = request()
        q['review']['model']['claims']['T']['routes'] = [['A','B']]
        self.assertEqual(cf.analyze(q)['report']['minimal_goal_disrupting_sets'], [['A'],['B']])
        q['review']['model']['claims']['X'] = {'state':'open','routes':[]}
        q['review']['model']['claims']['T']['routes'] = [['A','B','X']]
        self.assertIsNone(cf.analyze(q)['report']['minimal_goal_disrupting_sets'])

    def test_seeded_reference(self):
        rng = random.Random(2801)
        for _ in range(40):
            q = request()
            m = q['review']['model']
            for k in ['C','U']:
                m['claims'][k] = {'state':'established_external','routes':[]}
                m['evidence'][k] = dict(m['evidence']['A'])
            leaves = ['A','B','C','U']
            routes = [rng.sample(leaves,rng.randrange(1,5)) for _ in range(rng.randrange(1,6))]
            m['claims']['T']['routes'] = routes
            q['withhold'] = leaves
            report = cf.analyze(q)['report']
            cuts = []
            for n in range(5):
                for subset in combinations(leaves,n):
                    if all(set(subset)&set(r) for r in routes) and not any(set(c)<=set(subset) for c in cuts):
                        cuts.append(list(subset))
            self.assertEqual(report['minimal_goal_disrupting_sets'], cuts)

    def test_tect_and_tampering(self):
        f = fixture.ProvenanceTests('test_native_and_replay')
        f.setUp()
        self.addCleanup(f.doCleanups)
        q = {'review':{'mode':'tect','model':f.model,'events':[],'asof':fixture.NOW,'register':f.reg,'bindings':f.bind,'resources':None},'withhold':['A','B','C']}
        p = cf.analyze(q,f.root)
        self.assertEqual(p['report']['minimal_goal_disrupting_sets'], [['A','C'],['B','C']])
        (f.root/'A').write_text('tampered',encoding='utf-8')
        with self.assertRaises(ValueError):
            cf.render(q,p,f.root)

    def test_bounds_and_replay(self):
        for bad in ([],['A','A'],['C'],['Unknown'],['A']*6):
            q = request()
            q['withhold'] = bad
            with self.assertRaises(ValueError):
                cf.analyze(q)
        q = request()
        q['review']['model']['evidence']['A']['expires_at'] = q['review']['asof']
        with self.assertRaises(ValueError):
            cf.analyze(q)
        q = request()
        p = cf.analyze(q)
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            cf.replay(q,p)
        from unittest.mock import patch
        with patch.object(cf,'MAX_ASSIGNMENTS',1), self.assertRaisesRegex(ValueError,'assignment budget'):
            cf.analyze(q)

    def test_html_escaped_and_deterministic(self):
        q = request()
        q['review']['model']['claims']['A']['label'] = '<script>alert(1)</script>'
        p = cf.analyze(q)
        page = cf.render(q,p)
        self.assertEqual(page,cf.render(q,p))
        self.assertIn(b'&lt;script&gt;',page)
        self.assertNotIn(b'<script>',page)
        self.assertIn(b'None (baseline)',page)
        self.assertIn(b'A, B',page)
        self.assertIn(b'Complete replayed JSON',page)
