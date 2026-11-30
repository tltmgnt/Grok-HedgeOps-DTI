import random
import unittest
from unittest.mock import patch

from tools import tga_compression as c
from tga_core import persistence


class CompressionTests(unittest.TestCase):
    def test_shifted_barcode_collision(self):
        a,b = (c.topology(c.witness(x)) for x in (0,50))
        self.assertEqual(a['barcode'],[[100,300],[200,600]])
        self.assertEqual(b['barcode'],[[150,350],[250,650]])
        self.assertEqual(a['summary'],b['summary'])
        self.assertEqual(a['summary'],[2,400,600])

    def test_exact_encoding(self):
        self.assertEqual(c.expand([[100,300,2],[200,None,1]]),[[100,300],[100,300],[200,None]])
        for m in c.corpus():
            h = c.topology(m)
            self.assertEqual(c.expand(h['multiplicities']),h['barcode'])

    def test_no_persistence_call(self):
        with patch.object(persistence,'analyze',side_effect=AssertionError('unexpected persistence')):
            self.assertTrue(c.conventional(c.witness()))

    def test_permutations(self):
        rng = random.Random(3501)
        for m in c.corpus()[:12]:
            p = list(range(len(m))); rng.shuffle(p)
            other = [[m[i][j] for j in p] for i in p]
            self.assertEqual(c.conventional(m),c.conventional(other))
            self.assertEqual(c.topology(m),c.topology(other))

    def test_invalid_encoding(self):
        for bad in ([[1,2,True]],[[1,1,1]],[[0,1,121]],[[0,1,100],[1,2,100]],[[0,1,1],[0,1,1]]):
            with self.assertRaises(ValueError):
                c.expand(bad)

    def test_audit_reproducible(self):
        a = c.audit()
        self.assertEqual(a,c.audit())
        self.assertEqual(a['report']['exact_reconstructions'],62)
        self.assertGreater(a['report']['summary_collision_groups'],0)
        self.assertFalse(a['report']['empirical_validation_established'])
