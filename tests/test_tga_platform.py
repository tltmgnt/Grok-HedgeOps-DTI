import copy
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from tools import tga_platform as platform, tga_epistemic, tga_review, tga_counterfactual, tga_resilience
from test_tga_epistemic import request as epistemic
from test_tga_information import xor
from test_tga_counterfactual import request as cf
from test_tga_resilience import request as resilience
import test_tga_provenance as fixture


class PlatformTests(unittest.TestCase):
    def test_legacy_modes_unchanged(self):
        q = epistemic()
        cases = list(tga_review.examples().values()) + [q, {'mode':'information','model':xor()},
            {'mode':'robust','scenarios':q['scenarios']}, {'mode':'calibration','model':q['model']},
            {'mode':'dependence','model':q['model'],'groups':q['groups']}]
        for case in cases:
            with self.subTest(mode=case['mode']):
                self.assertEqual(platform.run(case)['report']['result'], tga_epistemic.run(case))

    def test_new_modes_and_replay(self):
        for mode, q, engine in [('counterfactual',cf(),tga_counterfactual),('resilience',resilience(),tga_resilience)]:
            request = {'mode':mode,'request':q}
            original = copy.deepcopy(request)
            p = platform.run(request)
            self.assertEqual(p['report']['result'], engine.analyze(q))
            self.assertTrue(platform.replay(request,p))
            self.assertEqual(request,original)
            p['report']['result']['report']['execution_authorized'] = 0
            with self.assertRaises(ValueError):
                platform.replay(request,p)

    def test_tect_artifacts_all_paths(self):
        f = fixture.ProvenanceTests('test_native_and_replay')
        f.setUp()
        self.addCleanup(f.doCleanups)
        q = {'mode':'tect','model':f.model,'events':[],'asof':fixture.NOW,'register':f.reg,'bindings':f.bind,'resources':None}
        cases = [q, {'mode':'counterfactual','request':{'review':q,'withhold':['A','B','C']}},
                 {'mode':'resilience','request':{'review':q,'domains':{k:[k] for k in ('A','B','C')},
                 'improvements':{},'failure_limit':2,'budget':0,'used':0,'reserve':0}}]
        packets = [platform.run(case,f.root) for case in cases]
        for case,p in zip(cases,packets):
            self.assertTrue(platform.replay(case,p,f.root))
            with self.assertRaises(ValueError):
                platform.run(case)
        (f.root/'A').write_text('tampered', encoding='utf-8')
        for case,p in zip(cases,packets):
            with self.assertRaises(ValueError):
                platform.replay(case,p,f.root)

    def test_cross_module_failure_equivalence(self):
        rng = random.Random(3001)
        for _ in range(60):
            q = cf()
            m = q['review']['model']
            for k in ('C','U'):
                m['claims'][k] = {'state':'established_external','routes':[]}
                m['evidence'][k] = dict(m['evidence']['A'])
            leaves = ['A','B','C','U']
            m['claims']['T']['routes'] = [rng.sample(leaves,rng.randint(1,4)) for _ in range(rng.randint(1,6))]
            q['withhold'] = leaves
            limit = rng.randint(1,2)
            c = platform.run({'mode':'counterfactual','request':q})['report']['result']['report']
            r = platform.run({'mode':'resilience','request':{'review':q['review'],'domains':{k:[k] for k in leaves},
                'improvements':{},'failure_limit':limit,'budget':0,'used':0,'reserve':0}})['report']['result']['report']
            self.assertEqual(c['baseline_sha256'],r['baseline_sha256'])
            self.assertEqual({tuple(s['withheld']):s['goal_supported'] for s in c['scenarios'] if len(s['withheld'])<=limit},
                             {tuple(s['failed_domains']):s['goal_supported'] for s in r['baseline_scenarios']})
            self.assertEqual([s for s in c['minimal_goal_disrupting_sets'] if len(s)<=limit],r['minimal_disruptive_domains'])

    def test_reject_invalid_contract(self):
        for q in (None, {'mode':'unknown'}, {'mode':'counterfactual','request':cf(),'extra':True}, {'mode':'resilience','request':[]}):
            with self.assertRaises(ValueError):
                platform.run(q)
        with self.assertRaises(ValueError):
            platform.run({'mode':'counterfactual','request':cf()}, Path('.'))
        q = {'mode':'resilience','request':resilience()}
        p = platform.run(q)
        self.assertIs(p['report']['deployment_authorized'],False)
        p['report']['deployment_authorized'] = 0
        with self.assertRaises(ValueError):
            platform.replay(q,p)

    def test_cli_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            q,p = Path(tmp)/'request.json',Path(tmp)/'report.json'
            q.write_text(json.dumps({'mode':'resilience','request':resilience()}),encoding='utf-8')
            cmd = [sys.executable,'-m','tools.tga_platform']
            cwd = Path(__file__).resolve().parents[1]
            p.write_bytes(subprocess.check_output(cmd+['run',str(q)],cwd=cwd))
            self.assertIn(b'REPLAY_PASS',subprocess.check_output(cmd+['replay',str(q),'--report',str(p)],cwd=cwd))
            q.write_text('{"mode":"resilience","mode":"information"}',encoding='utf-8')
            self.assertNotEqual(subprocess.run(cmd+['run',str(q)],cwd=cwd,capture_output=True).returncode,0)
