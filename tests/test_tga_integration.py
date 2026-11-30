"""Synthetic integration of temporal evidence, local TECT, bitset and planning."""
import unittest

import test_tga_provenance as provenance_fixture
from test_tga_provenance import NOW, START
from tga_core.bitset import analyze
from tga_core.dynamic import compare
from tga_core.optimization import plan
from tga_core.provenance import review


def vector(cost):
    return {'cost_microunits': cost, 'minutes': cost, 'calls': 0}


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        fixture = provenance_fixture.ProvenanceTests('test_native_and_replay')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.f = fixture

    def project(self, events):
        f = self.f
        packet = review(f.model, events, f.reg, f.bind, NOW, f.root)['report']
        return analyze(packet['projection']['snapshot']['mathos_model'])['report']

    def event(self, key):
        return {'claim': key, 'evidence_sha256': self.f.model['evidence'][key]['sha256'],
                'known_at': NOW, 'kind': 'REVOKED'}

    def test_alternative_and_mandatory_review(self):
        result = self.project([self.event('A')])
        self.assertEqual(result['minimal_completion_sets'], [[]])
        self.assertTrue(compare(self.f.model, [self.event('A')], START, NOW)['report']['goal_supported_after'])
        budget = plan(result['minimal_completion_sets'], {'Review': vector(1)}, ['Review'], vector(1), vector(0), vector(0))['report']
        self.assertEqual(budget['pareto_frontier'][0]['tasks'], ['Review'])
        self.assertFalse(budget['execution_authorized'])

    def test_multiple_revocations_and_budget(self):
        result = self.project([self.event('A'), self.event('C')])
        self.assertEqual(result['minimal_completion_sets'], [['A'], ['C']])
        self.assertEqual(result['minimal_blocking_sets'], [['A', 'C']])
        args = (result['minimal_completion_sets'], {'A': vector(2), 'C': vector(4), 'Review': vector(1)}, ['Review'])
        budget = plan(*args, vector(3), vector(0), vector(0))['report']
        self.assertEqual([r['tasks'] for r in budget['pareto_frontier']], [['A', 'Review']])
        self.assertEqual(plan(*args, vector(2), vector(0), vector(0))['report']['status'], 'NO_FEASIBLE_PLAN')

    def test_tampering_stops_pipeline(self):
        (self.f.root / 'A').write_text('modified', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'artifact digest mismatch'):
            self.project([])


if __name__ == '__main__':
    unittest.main()
