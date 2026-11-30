import unittest
from unittest.mock import patch

from tga_core import persistence
from tools import tga_qualification as q


class QualificationTests(unittest.TestCase):
    def test_exhaustive(self):
        result = q.exhaustive()
        self.assertEqual(result['filtrations'], 729)
        self.assertEqual(result['level_pairs'], 3991)
        self.assertEqual(result['status'], 'PASS')

    def test_dense_boundary(self):
        result = q.dense_boundary()
        self.assertEqual(result, {'status': 'PASS', 'assignments': 65536,
                                  'completion_sets': 12870, 'blocking_sets': 11440})

    def test_rank_reference_detects_tampering(self):
        matrix = [[0,1,2,1],[1,0,1,2],[2,1,0,1],[1,2,1,0]]
        report = persistence.analyze(matrix)['report']
        self.assertEqual(q.reference(matrix, report), 6)
        report['h1'] = []
        with self.assertRaisesRegex(ValueError, 'disagreement'):
            q.reference(matrix, report)

    def test_qualification_remains_hold(self):
        with patch.object(q, 'exhaustive', return_value={'status': 'PASS'}):
            result = q.qualify()
            self.assertEqual(result['native_checkout_adapter']['status'], 'NOT_RUN')
            self.assertEqual(result['independent_reviewer'], 'NOT_VERIFIED')
            self.assertEqual(result['release_disposition'], 'HOLD')
            self.assertIs(result['execution_authorized'], False)

    def test_native_failure_propagates(self):
        with patch.object(q, 'exhaustive', return_value={'status': 'PASS'}), \
             patch.object(q, 'native_acceptance', side_effect=ValueError('bad pin')):
            with self.assertRaisesRegex(ValueError, 'bad pin'):
                q.qualify('invalid')


if __name__ == '__main__':
    unittest.main()
