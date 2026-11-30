"""Adversarial regression tests for exact report types and TECT version binding."""
import copy
import sys
import types
import unittest
from unittest.mock import patch

import test_tga_provenance as fixture
import tga_core
from tga_core import bitset, dynamic, optimization, persistence, provenance, structural
from tools.tga_review import examples


class HardeningTests(unittest.TestCase):
    def assert_rejects_alias(self, make, verify):
        valid = make()
        self.assertTrue(verify(valid))
        for replacement in (0, 0.0):
            bad = copy.deepcopy(valid)
            bad['report']['execution_authorized'] = replacement
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                verify(bad)

    def test_bitset_aliases(self):
        model = {'schema': 1, 'goal': 'T', 'claims': {'T': {'state': 'open', 'routes': []}}}
        self.assert_rejects_alias(lambda: bitset.analyze(model), lambda r: bitset.replay(model, r))
        for replacement in (2.0, '2'):
            p = bitset.analyze(model)
            p['report']['assignments_evaluated'] = replacement
            with self.assertRaises(ValueError):
                bitset.replay(model, p)

    def test_dynamic_aliases(self):
        r = examples()['review']
        args = (r['model'], r['events'], '2026-01-01T00:00:00Z', r['asof'])
        self.assert_rejects_alias(lambda: dynamic.compare(*args), lambda p: dynamic.replay(*args, p))

    def test_optimization_aliases(self):
        r = examples()['review']['resources']
        args = ([['A'], ['B']], r['tasks'], r['mandatory'], r['budget'], r['used'], r['reserve'])
        self.assert_rejects_alias(lambda: optimization.plan(*args), lambda p: optimization.replay(*args, p))

    def test_structural_and_persistence_aliases(self):
        m = examples()['structural']['model']
        self.assert_rejects_alias(lambda: structural.analyze(m), lambda p: structural.replay(m, p))
        matrix = examples()['persistence']['matrix']
        self.assert_rejects_alias(lambda: persistence.analyze(matrix), lambda p: persistence.replay(matrix, p))

    def test_provenance_aliases_and_versions(self):
        f = fixture.ProvenanceTests('test_native_and_replay')
        f.setUp()
        self.addCleanup(f.doCleanups)
        args = (f.model, [], f.reg, f.bind, fixture.NOW, f.root)
        self.assert_rejects_alias(lambda: provenance.review(*args), lambda p: provenance.replay(*args, p))
        f.reg['evidence'][0]['claim_version'] = True
        with self.assertRaises(ValueError):
            provenance.review(*args)
        f.reg['evidence'][0]['claim_version'] = 1.0
        with self.assertRaises(ValueError):
            provenance.review(*args)

    def test_core_native_adapter_replay_wiring(self):
        # Isolated adapter wiring test, not a real pinned MathOS integration.
        r = examples()['review']
        workbench = types.ModuleType('tools.tga_workbench')
        workbench.analyze = lambda model, engine: {'execution_authorized': False}
        calls = []
        workbench.verify = lambda *args: calls.append(args)
        with patch.dict(sys.modules, {'tools.tga_workbench': workbench}):
            args = (r['model'], r['asof'])
            self.assert_rejects_alias(lambda: tga_core.analyze(*args, None), lambda p: tga_core.replay(*args, p, None))
            self.assertEqual(len(calls), 1)

    def test_exact_json_types(self):
        from tga_core import strict_equal
        self.assertTrue(strict_equal({'a': [True, 2, None]}, {'a': [True, 2, None]}))
        for a, b in ((False, 0), (True, 1), (1, 1.0), ([1], (1,)),
                     ({'a': 1}, {'a': True}), (float('nan'), float('nan')), (0.0, -0.0)):
            self.assertFalse(strict_equal(a, b))


if __name__ == '__main__':
    unittest.main()
