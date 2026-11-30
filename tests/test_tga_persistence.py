import copy
import random
import unittest

from tga_core.persistence import analyze, replay


def ring(n, near=1, far=2):
    return [[0 if i == j else near if (i-j) % n in (1, n-1) else far
             for j in range(n)] for i in range(n)]


class PersistenceTests(unittest.TestCase):
    def test_square(self):
        r = analyze(ring(4))['report']
        self.assertEqual(r['h0'], [{'birth': 0, 'death': 1}]*3 + [{'birth': 0, 'death': None}])
        self.assertEqual(r['h1'], [{'birth': 1, 'death': 2}])
        self.assertEqual(r['rank_oracle']['level_pairs_checked'], 6)

    def test_filled_triangle_and_single_vertex(self):
        self.assertEqual(analyze(ring(3))['report']['h1'], [])
        self.assertEqual(analyze([[0]])['report']['h0'], [{'birth': 0, 'death': None}])
        self.assertEqual(analyze([[0, 0], [0, 0]])['report']['zero_length_pairs']['h0'], 1)

    def test_two_loops_and_permutation(self):
        matrix = [[0 if i == j else 1 if i//4 == j//4 and (i-j) % 4 in (1, 3) else 2
                   if i//4 == j//4 else 3 for j in range(8)] for i in range(8)]
        r = analyze(matrix)['report']
        self.assertEqual(r['h1'], [{'birth': 1, 'death': 2}]*2)
        p = [7, 2, 0, 5, 3, 1, 4, 6]
        other = analyze([[matrix[i][j] for j in p] for i in p])['report']
        self.assertEqual((r['h0'], r['h1']), (other['h0'], other['h1']))

    def test_rank_oracle_seeded_and_boundary(self):
        rng = random.Random(1501)
        for _ in range(60):
            n = rng.randint(2, 9)
            matrix = [[0]*n for _ in range(n)]
            for i in range(n):
                for j in range(i):
                    matrix[i][j] = matrix[j][i] = rng.randrange(5)
            r = analyze(matrix)['report']
            self.assertEqual(r['rank_oracle']['status'], 'PASS')
            self.assertEqual(r['rank_oracle']['level_pairs_checked'], len(r['levels'])*(len(r['levels'])+1)//2)
        self.assertEqual(analyze(ring(16))['report']['simplices'], 696)

    def test_shift_and_replay(self):
        m = ring(4)
        before = copy.deepcopy(m)
        p = analyze(m)
        self.assertTrue(replay(m, p))
        self.assertEqual(m, before)
        self.assertEqual(analyze(ring(4, 11, 12))['report']['h1'], [{'birth': 11, 'death': 12}])
        p['report']['h1'][0]['death'] = 3
        with self.assertRaises(ValueError):
            replay(m, p)

    def test_invalid_and_budgets(self):
        for m in ([], [[1]], [[0,1],[2,0]], [[0,True],[True,0]], [[0,1],[1]], ring(17)):
            with self.assertRaises(ValueError):
                analyze(m)
        m = [[0]*9 for _ in range(9)]
        k = 1
        for i in range(9):
            for j in range(i):
                m[i][j] = m[j][i] = k
                k += 1
        with self.assertRaisesRegex(ValueError, 'level budget'):
            analyze(m)


if __name__ == '__main__':
    unittest.main()
