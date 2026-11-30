import copy
from itertools import combinations
import random
import unittest

from tga_core import persistence
from tools import tga_multiscale as m, tga_zigzag as z
from test_tga_zigzag import fixture


def request(pattern):
    q = fixture(pattern)
    del q['threshold']
    q['thresholds'] = [0,100,500,900]
    return q


def ranks(report):
    return {tuple(v[:4]):v[4] for v in report['rectangle_ranks']}


class MultiscaleTests(unittest.TestCase):
    def test_persistent_and_filled(self):
        h = m.analyze(request([[0],[0]]))['report']['homology']['h1']
        self.assertEqual(h['dimensions'],[[0,0,0],[1,1,1],[1,1,1],[0,0,0]])
        r = ranks(h)
        self.assertEqual(r[1,2,0,2],1)
        self.assertEqual(r[1,3,0,2],0)
        self.assertEqual(h['commuting_squares_checked'],6)
        self.assertEqual(ranks(m.analyze(request([[0],[1]]))['report']['homology']['h1'])[1,2,0,2],0)

    def test_slices_match_zigzag(self):
        rng = random.Random(4001)
        for _ in range(20):
            q = request([[],[],[]])
            for f in q['frames']:
                for a,b in combinations(range(8),2):
                    f['matrix'][a][b] = f['matrix'][b][a] = rng.choice([0,100,500,900])
            got = m.analyze(q)['report']['homology']
            for a,t in enumerate(q['thresholds']):
                want = z.analyze({'vertices':q['vertices'],'threshold':t,'frames':q['frames']})['report']['homology']
                for d in ('h0','h1'):
                    self.assertEqual(got[d]['slice_intervals'][a],want[d]['intervals'])
                    self.assertEqual(got[d]['dimensions'][a],want[d]['dimensions'])
                    r = ranks(got[d])
                    self.assertEqual([[i,j,r[a,a,i,j]] for i,j,_ in want[d]['generalized_ranks']],want[d]['generalized_ranks'])

    def test_cross_scale_snapshot_rank(self):
        rng = random.Random(4002)
        for _ in range(20):
            q = request([[],[],[]])
            for f in q['frames']:
                for a,b in combinations(range(8),2):
                    f['matrix'][a][b] = f['matrix'][b][a] = rng.choice([0,100,500,900])
            h = m.analyze(q)['report']['homology']
            for j,f in enumerate(q['frames']):
                p = persistence.analyze(f['matrix'])['report']
                for d in ('h0','h1'):
                    r = ranks(h[d])
                    for a,s in enumerate(q['thresholds']):
                        for b,t in enumerate(q['thresholds'][a:],a):
                            self.assertEqual(r[a,b,2*j,2*j],sum(v['birth']<=s and (v['death'] is None or t<v['death']) for v in p[d]))

    def test_rectangle_module_reference(self):
        rng = random.Random(4003)
        for _ in range(50):
            # Direct sums of authored rectangle modules on a 3x5 grid.
            rects = [(*sorted(rng.choices(range(3),k=2)),*sorted(rng.choices(range(5),k=2))) for _ in range(rng.randint(0,8))]
            live = {(a,i):[k for k,(x,y,s,t) in enumerate(rects) if x<=a<=y and s<=i<=t] for a in range(3) for i in range(5)}
            dims = [[len(live[a,i]) for i in range(5)] for a in range(3)]
            maps = {}
            def add(s,t):
                maps[s,t] = [1<<live[t].index(k) if k in live[t] else 0 for k in live[s]]
            for a in range(3):
                for i in (1,3):
                    add((a,i),(a,i-1)); add((a,i),(a,i+1))
                if a<2:
                    for i in range(5):
                        add((a,i),(a+1,i))
            self.assertEqual(m.check_squares(dims,maps),8)
            for a in range(3):
                for b in range(a,3):
                    for i in range(5):
                        for j in range(i,5):
                            self.assertEqual(m.rectangle_rank(dims,maps,a,b,i,j),sum(x<=a<=b<=y and s<=i<=j<=t for x,y,s,t in rects))

    def test_noncommuting_rejected_and_replay(self):
        with self.assertRaisesRegex(ValueError,'Noncommuting'):
            m.check_squares([[1,1],[1,1]],{((0,1),(0,0)):[1],((1,1),(1,0)):[0],((0,1),(1,1)):[1],((0,0),(1,0)):[1]})
        q = request([[0],[1]])
        before = copy.deepcopy(q)
        p = m.analyze(q)
        self.assertTrue(m.replay(q,p))
        self.assertEqual(q,before)
        p['report']['execution_authorized']=0
        with self.assertRaises(ValueError):
            m.replay(q,p)

    def test_maximum_grid_and_validation(self):
        q = request([[0],[1]]*4)
        r = m.analyze(q)['report']
        for h in r['homology'].values():
            self.assertEqual(len(h['rectangle_ranks']),1200)
            self.assertEqual(h['commuting_squares_checked'],42)
        for val in ([],[100,100],[900,100],[True],[0,1,2,3,4]):
            with self.assertRaises(ValueError):
                m.analyze(dict(q,thresholds=val))
        q['frames'][1]['known_at'] = '2026-02-01T00:00:00Z'
        with self.assertRaises(ValueError):
            m.analyze(q)
