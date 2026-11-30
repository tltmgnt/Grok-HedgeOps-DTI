import unittest

from tools import tga_benchmark as b


def bar(birth, death):
    return {'birth': birth, 'death': death}


class BenchmarkTests(unittest.TestCase):
    def test_matched_controls(self):
        left, right = (b.graph_features(b.matrix(f)) for f in b.FAMILIES)
        self.assertEqual(left['edges'], 9)
        self.assertEqual(left['cycle_rank'], 4)
        self.assertEqual(left['degree_sequence'], [3]*6)
        self.assertEqual(left['components'], 1)
        self.assertEqual((left.pop('triangles'), right.pop('triangles')), (0, 2))
        self.assertEqual(left, right)

    def test_matching_and_diagonal(self):
        self.assertTrue(b.within_bottleneck([bar(0, 10), bar(3, 5)], [bar(1, 9)], 1))
        self.assertFalse(b.within_bottleneck([bar(0, 10)], [bar(2, 10)], 1))
        self.assertFalse(b.within_bottleneck([bar(0, 10)], [], 4))
        self.assertTrue(b.within_bottleneck([bar(0, 10)], [], 5))
        self.assertTrue(b.within_bottleneck([], [], 0))

    def test_essential_bars(self):
        self.assertTrue(b.within_bottleneck([bar(0, None)], [bar(1, None)], 1))
        self.assertFalse(b.within_bottleneck([bar(0, None)], [], 100))
        self.assertFalse(b.within_bottleneck([bar(0, None)], [bar(2, None)], 1))

    def test_matching_reassigns(self):
        self.assertTrue(b.within_bottleneck([bar(1, 10), bar(0, 10)], [bar(0, 10), bar(2, 10)], 1))

    def test_reproducible_benchmark_and_limits(self):
        result = b.benchmark()
        self.assertEqual(result, b.benchmark())
        self.assertEqual(result['perturbations_checked'], 120)
        self.assertEqual(result['dimension_checks'], 240)
        self.assertEqual([r['long_h1'] for r in result['fixtures'].values()], [4, 2])
        self.assertFalse(result['incremental_value_over_triangle_count_established'])
        self.assertFalse(result['empirical_market_validation'])
        self.assertFalse(result['execution_authorized'])
        self.assertEqual(result['release_disposition'], 'HOLD')
