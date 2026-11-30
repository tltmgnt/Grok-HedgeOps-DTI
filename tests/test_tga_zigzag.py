import copy
from itertools import combinations
import random
import unittest

from tga_core import persistence
from tools import tga_zigzag as z


def fixture(pattern):
    loops = [[(0,1),(1,2),(2,3),(0,3)],[(4,5),(5,6),(6,7),(4,7)]]
    frames = []
    for i,choice in enumerate(pattern,1):
        edges = set(e for j in choice for e in loops[j])
        matrix = [[0 if a==b else 100 if tuple(sorted((a,b))) in edges else 900 for b in range(8)] for a in range(8)]
        at = f'2026-01-{i:02d}T00:00:00Z'
        frames.append({'at':at,'known_at':at,'matrix':matrix})
    return {'vertices':[f'V{i}' for i in range(8)],'threshold':100,'frames':frames}


class ZigzagTests(unittest.TestCase):
    def test_same_ranks_different_continuity(self):
        same = z.analyze(fixture([[0],[0]]))['report']['homology']['h1']
        switched = z.analyze(fixture([[0],[1]]))['report']['homology']['h1']
        self.assertEqual(same['dimensions'],[1,1,1])
        self.assertEqual(same['intervals'],[{'start':0,'end':2,'multiplicity':1}])
        self.assertEqual(switched['dimensions'],[1,0,1])
        self.assertEqual(switched['intervals'],[{'start':0,'end':0,'multiplicity':1},{'start':2,'end':2,'multiplicity':1}])

    def test_partial_continuity(self):
        h = z.analyze(fixture([[0],[0,1],[1]]))['report']['homology']['h1']
        self.assertEqual(h['dimensions'],[1,1,2,1,1])
        self.assertEqual(h['intervals'],[{'start':0,'end':2,'multiplicity':1},{'start':2,'end':4,'multiplicity':1}])

    def test_filled_cycle(self):
        q = fixture([[0],[0],[0]])
        q['frames'][1]['matrix'][0][2] = q['frames'][1]['matrix'][2][0] = 100
        h = z.analyze(q)['report']['homology']['h1']
        self.assertEqual(h['dimensions'],[1,1,0,1,1])
        self.assertEqual(h['intervals'],[{'start':0,'end':1,'multiplicity':1},{'start':3,'end':4,'multiplicity':1}])

    def test_interval_module_reference(self):
        rng = random.Random(3901)
        for _ in range(100):
            n = rng.randint(1,7)
            bars = [tuple(sorted(rng.choices(range(n),k=2))) for _ in range(rng.randint(0,8))]
            live = [[k for k,(a,b) in enumerate(bars) if a<=i<=b] for i in range(n)]
            # Random invertible coordinate changes via elementary column operations.
            bases = [[1<<j for j in range(len(v))] for v in live]
            for basis in bases:
                if len(basis)>1:
                    for _ in range(12):
                        a,b = rng.sample(range(len(basis)),2)
                        basis[a] ^= basis[b]
            arrows = []
            for i in range(n-1):
                a,b = (i,i+1) if rng.randrange(2) else (i+1,i)
                target = z.Basis()
                for j,c in enumerate(bases[b]):
                    target.add(c,1<<j)
                cols = []
                for c in bases[a]:
                    v = sum(1<<live[b].index(k) for j,k in enumerate(live[a]) if c>>j&1 and k in live[b])
                    rem,l = target.reduce(v)
                    self.assertEqual(rem,0)
                    cols.append(l)
                arrows.append((a,b,cols))
            out = z.decompose(list(map(len,live)),arrows)
            self.assertEqual(out['intervals'],[{'start':a,'end':b,'multiplicity':bars.count((a,b))} for a,b in sorted(set(bars))])

    def test_snapshot_dimensions_against_exact(self):
        rng = random.Random(3902)
        for _ in range(30):
            q = fixture([[],[],[]])
            for f in q['frames']:
                for a,b in combinations(range(8),2):
                    f['matrix'][a][b] = f['matrix'][b][a] = rng.choice([0,100,900])
            r = z.analyze(q)['report']['homology']
            for i,f in enumerate(q['frames']):
                p = persistence.analyze(f['matrix'])['report']
                for dim in ('h0','h1'):
                    self.assertEqual(r[dim]['dimensions'][2*i],sum(b['birth']<=100 and (b['death'] is None or b['death']>100) for b in p[dim]))

    def test_replay_and_bounds(self):
        q = fixture([[0],[1]])
        original = copy.deepcopy(q)
        r = z.analyze(q)
        self.assertTrue(z.replay(q,r))
        self.assertEqual(q,original)
        r['report']['execution_authorized'] = 0
        with self.assertRaises(ValueError):
            z.replay(q,r)
        for field,val in [('threshold',True),('vertices',['A']*8),('frames',[])]:
            with self.assertRaises(ValueError):
                z.analyze(dict(q,**{field:val}))
        q['frames'][1]['at'] = q['frames'][0]['at']
        with self.assertRaises(ValueError):
            z.analyze(q)
