import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from random import Random

from tools import tga_challenge as c
from test_tga_prospective import fixture, lock


def run(d,l):
    p = lock(d)
    f = c.prepare(d,p)
    return c.evaluate(d,p,f,f['sha256'],l)['report']


class ChallengeTests(unittest.TestCase):
    def test_stronger_baseline_eliminates_increment(self):
        d,l = fixture()
        r = run(d,l)
        self.assertEqual(r['average_precision'], {'fixed':.5,'fixed_h1':1.,'weighted':1.,
            'weighted_h1':1.,'h1_only':1.,'weighted_stump':1.,'weighted_h1_stump':1.})
        self.assertEqual(r['original_primary_delta'],.5)
        self.assertEqual(r['strong_primary_delta'],0.)
        self.assertEqual(r['lower_percentile_2_5'],0.)
        self.assertEqual(r['status'],'CRITERION_NOT_MET')
        self.assertFalse(r['empirical_validation_established'])

    def test_matched_negative_control(self):
        d,l = fixture()
        rng = Random(3302)
        for split in ('train','holdout'):
            rows = d[split]
            for i in range(0,len(rows),2):
                source = copy.deepcopy(rows[i+rng.randrange(2)]['matrix'])
                for j in (i,i+1):
                    rows[j]['matrix'] = copy.deepcopy(source)
        r = run(d,l)
        self.assertEqual(set(r['average_precision'].values()),{.5})
        self.assertEqual(r['status'],'CRITERION_NOT_MET')

    def test_permutation_invariance(self):
        d,_ = fixture()
        row = d['train'][0]
        want = c.features(row)
        rng = Random(3303)
        for _ in range(30):
            perm = list(range(4)); rng.shuffle(perm)
            other = dict(row,matrix=[[row['matrix'][i][j] for j in perm] for i in perm])
            self.assertEqual(want,c.features(other))

    def test_frozen_integrity(self):
        d,l = fixture(); p = lock(d); f = c.prepare(d,p)
        original = copy.deepcopy(d)
        c.evaluate(d,p,f,f['sha256'],l)
        self.assertEqual(d,original)
        bad = copy.deepcopy(f); bad['report']['predictions'][0]['scores']['weighted'] += 1
        with self.assertRaises(ValueError):
            c.evaluate(d,p,bad,f['sha256'],l)
        l['H0']['known_at'] = d['protocol']['freeze_at']
        with self.assertRaises(ValueError):
            c.evaluate(d,p,f,f['sha256'],l)

    def test_inconclusive(self):
        d,l = fixture(); d['protocol']['min_families'] = 13
        self.assertEqual(run(d,l)['status'],'INCONCLUSIVE')
        d,l = fixture()
        for v in l.values(): v['outcome'] = 0
        self.assertEqual(run(d,l)['status'],'INCONCLUSIVE')

    def test_cli(self):
        d,l = fixture(); p = lock(d)
        with tempfile.TemporaryDirectory() as tmp:
            a,f,z = (Path(tmp)/k for k in ('data.json','freeze.json','labels.json'))
            a.write_text(json.dumps(d)); z.write_text(json.dumps(l))
            cmd = [sys.executable,'-m','tools.tga_challenge']
            cwd = Path(__file__).resolve().parents[1]
            f.write_bytes(subprocess.check_output(cmd+['prepare',str(a),'--protocol-sha',p],cwd=cwd))
            sha = json.loads(f.read_text())['sha256']
            r = json.loads(subprocess.check_output(cmd+['evaluate',str(a),'--protocol-sha',p,'--frozen',str(f),'--freeze-sha',sha,'--labels',str(z)],cwd=cwd))
            self.assertEqual(r['report']['status'],'CRITERION_NOT_MET')
