import copy
import random
import unittest
from unittest.mock import patch

from tga_core import fingerprint, persistence
from tools import tga_temporal as t


def fixture():
    square = [[0,100,900,100],[100,0,100,900],[900,100,0,100],[100,900,100,0]]
    filled = copy.deepcopy(square)
    filled[0][2] = filled[2][0] = 100
    frames = []
    for i,m in enumerate([filled,square,square,filled,square],1):
        at = f'2026-01-0{i}T00:00:00Z'
        frames.append({'at':at,'known_at':at,'matrix':copy.deepcopy(m)})
    return {'policy':{'vertices':['A','B','C','D'],'query_birth':100,'query_death':500,'min_rank':1,'change_threshold':1,'verify_exact':True},'frames':frames}


class TemporalTests(unittest.TestCase):
    def test_observed_episodes(self):
        r = t.analyze(fixture())['report']
        self.assertEqual([v['record']['h1_query_rank'] for v in r['records']],[0,1,1,0,1])
        self.assertEqual([v['record']['change_alert'] for v in r['records']],[None,True,False,True,True])
        self.assertEqual([v['observations'] for v in r['observed_episodes']],[2,1])
        self.assertEqual(r['observed_episodes'][0]['first_observed_clear_at'],'2026-01-04T00:00:00Z')
        self.assertIsNone(r['observed_episodes'][1]['first_observed_clear_at'])
        self.assertEqual(r['exact_crosscheck'],'PASS')

    def test_prefix_and_chain(self):
        q = fixture()
        r = t.analyze(q)['report']
        prev = r['policy_sha256']
        for i,v in enumerate(r['records']):
            self.assertEqual(v['record']['previous_sha256'],prev)
            self.assertEqual(v['sha256'],fingerprint(v['record']))
            prev = v['sha256']
            short = dict(q,frames=q['frames'][:i+1])
            self.assertEqual(t.analyze(short)['report']['records'],r['records'][:i+1])
        self.assertEqual(prev,r['chain_head_sha256'])

    def test_rank_reference(self):
        rng = random.Random(3801)
        for _ in range(60):
            matrices = []
            for j in range(2):
                m = [[0]*5 for _ in range(5)]
                for a in range(5):
                    for b in range(a+1,5):
                        m[a][b] = m[b][a] = rng.randrange(6)
                matrices.append(m)
            x,y = [persistence.analyze(m)['report'] for m in matrices]
            for dim in ('h0','h1'):
                vals = []
                for s in range(6):
                    for u in range(s,6):
                        ranks = [len([b for b in z[dim] if b['birth']<=s and (b['death'] is None or b['death']>u)]) for z in (x,y)]
                        vals.append(abs(ranks[0]-ranks[1]))
                self.assertEqual(t.change(x,y,dim)['distance'],max(vals))

    def test_edge_change_without_rank_change(self):
        q = fixture()
        a = q['frames'][0]['matrix']
        p = [1,0,2,3]
        q['frames'][1]['matrix'] = [[a[i][j] for j in p] for i in p]
        r = t.analyze(q)['report']['records'][1]['record']
        self.assertGreater(r['changed_edges'],0)
        self.assertFalse(r['change_alert'])
        self.assertEqual(r['rank_change']['h1']['distance'],0)

    def test_validation(self):
        for field,value in [('known_at','2026-01-02T00:00:00Z'),('at','2025-12-31T00:00:00Z'),('matrix',[[0]])]:
            q = fixture()
            q['frames'][0][field] = value
            with self.assertRaises(ValueError):
                t.analyze(q)
        q = fixture()
        q['frames'][1]['at'] = q['frames'][0]['at']
        q['frames'][1]['known_at'] = q['frames'][0]['at']
        with self.assertRaises(ValueError):
            t.analyze(q)
        q = fixture()
        q['policy']['vertices'][0] = 'B'
        with self.assertRaises(ValueError):
            t.analyze(q)

    def test_replay_optional_exact(self):
        q = fixture()
        q['policy']['verify_exact'] = False
        original = copy.deepcopy(q)
        with patch.object(persistence,'analyze',side_effect=AssertionError('unexpected exact call')):
            r = t.analyze(q)
            self.assertTrue(t.replay(q,r))
        self.assertEqual(q,original)
        self.assertEqual(r['report']['exact_crosscheck'],'NOT_RUN')
        r['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            t.replay(q,r)
