import copy
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tga_core import fingerprint
from tools import tga_prospective as b


def fixture():
    # Only the edge weights vary. At fixed threshold sweeps the two graphs
    # have identical conventional features, but distinct H1 durations.
    def row(i, split, y):
        low,high = (100,200) if y else (100,150)
        m = [[0]*4 for _ in range(4)]
        for a,c in combinations(range(4),2):
            m[a][c] = m[c][a] = low if (c-a)%2 else high
        result = {'id':f'{split}{i}','family':f'{split}G{i//2}',
                  'forecast_at':'2026-01-01T00:00:00Z' if split=='T' else '2026-01-10T00:00:00Z',
                  'features_known_at':'2026-01-01T00:00:00Z','metadata_ppm':[500000,500000],'matrix':m}
        if split=='T':
            result.update(outcome=y,known_at='2026-01-02T00:00:00Z')
        return result
    train = [row(i,'T',i%2) for i in range(20)]
    holdout = [row(i,'H',i%2) for i in range(24)]
    p = {'schema':'tga-prospective/1','cutoff':'2026-01-03T00:00:00Z','freeze_at':'2026-01-11T00:00:00Z','end':'2026-02-01T00:00:00Z',
         'embargo_days':5,'min_families':10,'min_delta_ppm':100000,'train_sha256':fingerprint(train),'holdout_sha256':fingerprint(holdout)}
    labels = {r['id']:{'outcome':i%2,'known_at':'2026-01-12T00:00:00Z'} for i,r in enumerate(holdout)}
    return {'protocol':p,'train':train,'holdout':holdout},labels


def lock(d):
    for k in ('train','holdout'):
        d['protocol'][k+'_sha256'] = fingerprint(d[k])
    return fingerprint(d['protocol'])


class ProspectiveTests(unittest.TestCase):
    def test_synthetic_increment(self):
        d,l = fixture()
        p = lock(d)
        f = b.prepare(d,p)
        r = b.evaluate(d,p,f,f['sha256'],l)['report']
        self.assertEqual(r['average_precision'],{'metadata':.5,'conventional':.5,'augmented':1.0})
        self.assertEqual(r['lower_percentile_2_5'],.5)
        self.assertEqual(r['status'],'CRITERION_MET')
        self.assertEqual(r['bootstrap_valid_draws'],1000)
        self.assertFalse(r['empirical_validation_established'])
        self.assertEqual(r['release_disposition'],'HOLD')

    def test_ties_and_reference(self):
        self.assertEqual(b.average_precision([4,4,2,1],[1,0,1,0],[1]*4),Fraction(7,12))
        self.assertEqual(b.average_precision([4,4,2,1],[0,1,1,0],[1]*4),Fraction(7,12))
        self.assertIsNone(b.average_precision([1,2],[1,1],[1,1]))
        # Integer-weighted cluster resampling equals explicitly duplicated rows.
        self.assertEqual(b.average_precision([4,2,1],[1,0,1],[2,3,1]),b.average_precision([4,4,2,2,2,1],[1,1,0,0,0,1],[1]*6))

    def test_temporal_and_family_rejection(self):
        for field,val in [('family','TG0'),('features_known_at','2026-01-11T00:00:00Z'),('forecast_at','2026-01-05T00:00:00Z'),('outcome',1)]:
            d,_ = fixture()
            d['holdout'][0][field] = val
            with self.assertRaises(ValueError):
                b.prepare(d,lock(d))
        d,_ = fixture()
        d['train'][0]['known_at'] = '2026-01-04T00:00:00Z'
        with self.assertRaises(ValueError):
            b.prepare(d,lock(d))

    def test_freeze_and_label_integrity(self):
        d,l = fixture()
        p = lock(d)
        f = b.prepare(d,p)
        bad = copy.deepcopy(f)
        bad['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            b.evaluate(d,p,bad,f['sha256'],l)
        with self.assertRaises(ValueError):
            b.evaluate(d,p,f,'0'*64,l)
        d['holdout'][0]['metadata_ppm'][0] = 0
        with self.assertRaises(ValueError):
            b.prepare(d,p)
        d,l = fixture()
        l['H0']['known_at'] = d['protocol']['freeze_at']
        with self.assertRaises(ValueError):
            b.evaluate(d,p,f,f['sha256'],l)
        del l['H0']
        with self.assertRaises(ValueError):
            b.evaluate(d,p,f,f['sha256'],l)

    def test_inconclusive_and_failed_criterion(self):
        d,l = fixture()
        d['protocol']['min_families'] = 13
        p = lock(d)
        f = b.prepare(d,p)
        self.assertEqual(b.evaluate(d,p,f,f['sha256'],l)['report']['status'],'INCONCLUSIVE')
        d['protocol']['min_families'] = 10
        d['protocol']['min_delta_ppm'] = 500000
        p = lock(d)
        f = b.prepare(d,p)
        self.assertEqual(b.evaluate(d,p,f,f['sha256'],l)['report']['status'],'CRITERION_NOT_MET')
        for v in l.values():
            v['outcome'] = 1
        self.assertEqual(b.evaluate(d,p,f,f['sha256'],l)['report']['status'],'INCONCLUSIVE')

    def test_cli(self):
        d,l = fixture()
        p = lock(d)
        with tempfile.TemporaryDirectory() as tmp:
            a,f,z = (Path(tmp)/k for k in ('data.json','freeze.json','labels.json'))
            a.write_text(json.dumps(d)); z.write_text(json.dumps(l))
            cmd = [sys.executable,'-m','tools.tga_prospective']
            cwd = Path(__file__).resolve().parents[1]
            f.write_bytes(subprocess.check_output(cmd+['prepare',str(a),'--protocol-sha',p],cwd=cwd))
            sha = json.loads(f.read_text())['sha256']
            r = json.loads(subprocess.check_output(cmd+['evaluate',str(a),'--protocol-sha',p,'--frozen',str(f),'--freeze-sha',sha,'--labels',str(z)],cwd=cwd))
            self.assertEqual(r['report']['status'],'CRITERION_MET')
            a.write_text('{"protocol":{},"protocol":{}}')
            self.assertNotEqual(subprocess.run(cmd+['prepare',str(a),'--protocol-sha',p],cwd=cwd,capture_output=True).returncode,0)
