import copy
from functools import lru_cache
from itertools import combinations
import random
import unittest
from unittest.mock import patch

from tga_core import persistence
from tools import tga_compression as c, tga_multiresolution as m


def request(matrix=None,**kw):
    return dict({'matrix':c.witness() if matrix is None else matrix,'max_error_ticks':100,
                 'target_levels':3,'long_duration_ticks':250,'resolve_count':False},**kw)


def matching(a,b,e):
    """Independent small-diagram exhaustive matching with diagonal deletion."""
    def diagonal(v):
        return v['death'] is not None and v['death']-v['birth']<=2*e
    def near(u,v):
        return abs(u['birth']-v['birth'])<=e and ((u['death'] is None and v['death'] is None) or
            (u['death'] is not None and v['death'] is not None and abs(u['death']-v['death'])<=e))
    @lru_cache(None)
    def visit(i,mask):
        if i==len(a):
            return all(mask>>j&1 or diagonal(v) for j,v in enumerate(b))
        return (diagonal(a[i]) and visit(i+1,mask)) or any(not mask>>j&1 and near(a[i],v) and visit(i+1,mask|1<<j) for j,v in enumerate(b))
    return visit(0,0)


class MultiresolutionTests(unittest.TestCase):
    def test_cover_reference(self):
        rng = random.Random(3601)
        for _ in range(100):
            levels = sorted({0,*rng.sample(range(1,25),8)})
            cap = rng.randrange(8)
            # Independent dynamic programming across sorted contiguous partitions.
            def optimum(e):
                rest = [x for x in levels if x>e]
                @lru_cache(None)
                def dp(i):
                    return 0 if i==len(rest) else 1+min(dp(j+1) for j in range(i,len(rest)) if rest[j]-rest[i]<=2*e)
                return 1+dp(0)
            for e in range(cap+1):
                self.assertEqual(len(set(m.cover(levels,e).values())),optimum(e))
            target = rng.randint(1,len(levels))
            attainable = min((optimum(e) for e in range(cap+1)))
            best = next(e for e in range(cap+1) if optimum(e)<=max(target,attainable))
            chosen = m.choose(levels,cap,target)
            self.assertEqual(max(abs(a-b) for a,b in chosen.items()),best)

    def test_matching_and_count_reference(self):
        rng = random.Random(3602)
        for matrix in c.corpus():
            q = request(matrix,max_error_ticks=rng.randint(0,300),target_levels=rng.randint(1,5),long_duration_ticks=rng.randint(0,600))
            r = m.analyze(q)['report']
            orig = persistence.analyze(matrix)['report']
            approx = r['result']['report']
            e = r['bottleneck_upper_bound_ticks']
            self.assertLessEqual(e,q['max_error_ticks'])
            for dim in ('h0','h1'):
                self.assertTrue(matching(orig[dim],approx[dim],e))
            count = sum(v['death'] is None or v['death']-v['birth']>q['long_duration_ticks'] for v in orig['h1'])
            bounds = r['long_h1_count']
            self.assertLessEqual(bounds['lower'],count)
            if bounds['upper'] is not None:
                self.assertGreaterEqual(bounds['upper'],count)

    def test_fallback_and_no_hidden_exact_call(self):
        q = request(target_levels=3,max_error_ticks=300,long_duration_ticks=250)
        original = persistence.analyze
        with patch.object(persistence,'analyze',wraps=original) as fn:
            r = m.analyze(q)['report']
            self.assertEqual(fn.call_count,1)
            self.assertFalse(r['long_h1_count']['exact'])
        with patch.object(persistence,'analyze',wraps=original) as fn:
            r = m.analyze(dict(q,resolve_count=True))['report']
            self.assertEqual(fn.call_count,2)
            self.assertTrue(r['exact_fallback'])
            self.assertEqual(r['long_h1_count'],{'lower':1,'upper':1,'exact':True})
            self.assertFalse(r['target_met'])

    def test_certified_count_without_exact(self):
        matrix = [[0,100,900,100],[100,0,100,900],[900,100,0,100],[100,900,100,0]]
        r = m.analyze(request(matrix,target_levels=2,max_error_ticks=100,long_duration_ticks=400,resolve_count=True))['report']
        self.assertEqual(r['long_h1_count'],{'lower':1,'upper':1,'exact':True})
        self.assertFalse(r['exact_fallback'])
        self.assertTrue(r['target_met'])
        self.assertFalse(r['exact_original_barcode'])

    def test_soft_target_and_exact(self):
        r = m.analyze(request(max_error_ticks=0,target_levels=1))['report']
        self.assertFalse(r['target_met'])
        self.assertTrue(r['exact_original_barcode'])
        self.assertEqual(r['bottleneck_upper_bound_ticks'],0)
        self.assertEqual(m.count_bounds([{'birth':0,'death':100}],50,100),{'lower':0,'upper':1,'exact':False})
        self.assertIsNone(m.count_bounds([],50,99)['upper'])

    def test_validation_and_replay(self):
        q = request()
        original = copy.deepcopy(q)
        p = m.analyze(q)
        self.assertEqual(q,original)
        self.assertTrue(m.replay(q,p))
        p['report']['execution_authorized']=0
        with self.assertRaises(ValueError):
            m.replay(q,p)
        for change in ({'target_levels':True},{'max_error_ticks':-1},{'resolve_count':1},{'long_duration_ticks':1001}):
            with self.assertRaises(ValueError):
                m.analyze(dict(q,**change))
