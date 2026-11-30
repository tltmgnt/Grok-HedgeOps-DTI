import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import tga_epistemic as unified, tga_review
from tga_core import calibration, dependence, information, robust
from test_tga_calibration import model
from test_tga_information import xor
from test_tga_robust import scenarios


def request(three=False):
    m = model()
    s = scenarios()
    if not three:
        del s['AC']
    names = sorted(s)
    m['priors'] = {k: 1 for k in names}
    for row in m['records']:
        row['probabilities_ppm'] = {k: 800000 if i == 0 else 200000 for i,k in enumerate(names)}
    return {'mode': 'epistemic', 'model': m, 'groups': {r['id']: 'Same' for r in m['records']}, 'scenarios': s}


class EpistemicTests(unittest.TestCase):
    def test_existing_modes_unchanged(self):
        for r in tga_review.examples().values():
            self.assertEqual(unified.run(r)['report']['result'], tga_review.run(r))

    def test_new_modes(self):
        r = request()
        cases = [({'mode':'information', 'model':xor()}, information.analyze(xor())),
                 ({'mode':'robust', 'scenarios':r['scenarios']}, robust.analyze(r['scenarios'])),
                 ({'mode':'calibration', 'model':r['model']}, calibration.analyze(r['model'])),
                 ({'mode':'dependence', 'model':r['model'], 'groups':r['groups']}, dependence.analyze(r['model'], r['groups']))]
        for query, expected in cases:
            self.assertEqual(unified.run(query)['report']['result'], expected)

    def test_combined_shared_policy(self):
        r = request()
        r['scenarios']['AB']['worlds'][0]['weight'] = 5
        original = copy.deepcopy(r)
        p = unified.run(r)
        out = p['report']['result']
        self.assertEqual(out['robust'], robust.analyze(r['scenarios']))
        for label in ('naive', 'capped'):
            w = out['dependence']['report'][label+'_model_weights']
            v = out['robust']['report']['policy']['scenario_values']
            self.assertAlmostEqual(out['shared_policy_weighted_net_bits'][label], sum(w[k]*v[k]['net_bits'] for k in v))
        self.assertFalse(out['weighting_changes_policy'])
        self.assertEqual(r, original)
        self.assertTrue(unified.replay(r, p))

    def test_stop_cannot_be_overridden(self):
        p = unified.run(request(True))['report']
        self.assertEqual(p['result']['robust']['report']['status'], 'STOP_OPTIONAL_RESEARCH')
        self.assertEqual(p['result']['shared_policy_weighted_net_bits'], {'naive':0.0, 'capped':0.0})
        self.assertIs(p['mandatory_obligations_waived'], False)
        self.assertIs(p['execution_authorized'], False)

    def test_invalid_binding_and_replay(self):
        r = request()
        p = unified.run(r)
        p['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            unified.replay(r, p)
        p = unified.run(r)
        p['report']['result']['robust']['report']['policy']['worst_net_bits'] += .1
        with self.assertRaises(ValueError):
            unified.replay(r, p)
        r['scenarios']['Other'] = r['scenarios'].pop('AB')
        with self.assertRaisesRegex(ValueError, 'identifiers'):
            unified.run(r)
        with self.assertRaises(ValueError):
            unified.run({'mode':'information', 'model':xor(), 'extra':True})

    def test_cli_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            q, p = Path(tmp)/'request.json', Path(tmp)/'report.json'
            q.write_text(json.dumps(request()), encoding='utf-8')
            cmd = [sys.executable, '-m', 'tools.tga_epistemic']
            root = Path(__file__).resolve().parents[1]
            result = subprocess.check_output(cmd+['run', str(q)], cwd=root)
            p.write_bytes(result)
            self.assertIn(b'REPLAY_PASS', subprocess.check_output(cmd+['replay', str(q), '--report', str(p)], cwd=root))
            q.write_text('{"mode":"information","mode":"robust"}', encoding='utf-8')
            self.assertNotEqual(subprocess.run(cmd+['run', str(q)], cwd=root, capture_output=True).returncode, 0)
