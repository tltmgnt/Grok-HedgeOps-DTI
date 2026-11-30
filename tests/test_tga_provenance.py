import copy
import hashlib
import tempfile
import unittest
from pathlib import Path
from tga_core.provenance import review, replay

NOW = '2026-11-30T12:00:00Z'
START = '2026-11-01T00:00:00Z'
END = '2026-12-01T00:00:00Z'


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.model = {'schema': 'tga-core/1', 'goal': 'G', 'claims': {}, 'evidence': {}}
        self.reg = {'schema_version': 'tect-evidence-v1', 'repository': 'tltmgnt/Grok-HedgeOps-DTI',
                    'canonical_tect': {'repository': 'tltmgnt/ResearchOs', 'runtime': 'tect_runtime', 'version': '0.1.0'},
                    'policy_version': '1.0', 'independent_reproduction_verified': False,
                    'deployment_authorized': False, 'claims': [], 'evidence': [], 'reviews': []}
        self.bind = {}
        for key in ('A', 'B', 'C'):
            path = self.root / key
            path.write_text(key, encoding='utf-8')
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.model['claims'][key] = {'state': 'established_external', 'routes': []}
            self.model['evidence'][key] = {'sha256': digest, 'source': key, 'known_at': START, 'expires_at': END}
            self.reg['claims'].append({'id': key, 'version': 1, 'statement': key, 'scope': 'scope', 'source_ref': key,
                                       'limitations': 'synthetic only', 'assumptions': ['synthetic'], 'state': 'SUPPORTED',
                                       'dependencies': [], 'deployment_authorized': False})
            self.reg['evidence'].append({'id': key, 'claim_id': key, 'claim_version': 1, 'kind': 'validation',
                                         'result': 'PASS', 'actor': key, 'source_id': key, 'method': 'fixture', 'group': key,
                                         'scope': 'scope', 'assumptions': 'synthetic', 'observed_at': START,
                                         'expires_at': END, 'artifact_path': key, 'sha256': digest})
            self.bind[key] = {'claim_id': key, 'claim_version': 1, 'scope': 'scope', 'evidence_id': key}
        self.model['claims']['G'] = {'state': 'derived', 'routes': [['A', 'B'], ['C']]}

    def run_review(self, events=()):
        return review(self.model, list(events), self.reg, self.bind, NOW, self.root)

    def test_native_and_replay(self):
        original = copy.deepcopy((self.model, self.reg, self.bind))
        packet = self.run_review()
        r = packet['report']
        self.assertEqual(r['blockers'], {})
        self.assertEqual(r['declared_lineage_groups'], [['A'], ['B'], ['C']])
        for flag in ('source_independence_verified', 'provenance_authenticated', 'promotion_authorized', 'execution_authorized'):
            self.assertIs(r[flag], False)
        self.assertTrue(replay(self.model, [], self.reg, self.bind, NOW, self.root, packet))
        self.assertEqual((self.model, self.reg, self.bind), original)
        packet['report']['promotion_authorized'] = True
        with self.assertRaises(ValueError):
            replay(self.model, [], self.reg, self.bind, NOW, self.root, packet)

    def test_lineage_transitive(self):
        self.reg['evidence'][1]['group'] = ' a '
        self.reg['evidence'][2]['actor'] = 'B'
        self.assertEqual(self.run_review()['report']['declared_lineage_groups'], [['A', 'B', 'C']])

    def test_missing_and_scope_mismatch(self):
        del self.bind['A']
        self.bind['B']['scope'] = 'different'
        r = self.run_review()['report']
        self.assertIn('MISSING_BINDING', r['blockers']['A'])
        self.assertIn('CLAIM_SCOPE_OR_VERSION_MISMATCH', r['blockers']['B'])
        self.assertEqual(r['projection']['snapshot']['affected_claims'], ['A', 'B', 'G'])
        self.assertEqual(r['declared_lineage_groups'], [['C']])

    def test_tampered_artifact_and_expiry(self):
        (self.root / 'A').write_text('tampered', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'artifact digest mismatch'):
            self.run_review()
        (self.root / 'A').write_text('A', encoding='utf-8')
        self.reg['evidence'][0]['expires_at'] = NOW
        with self.assertRaisesRegex(ValueError, 'expired/future evidence'):
            self.run_review()

    def test_transitive_tect_failure(self):
        self.reg['claims'][0]['dependencies'] = ['B']
        self.reg['claims'][1]['dependencies'] = ['C']
        self.reg['evidence'].append(dict(self.reg['evidence'][2], id='conflict', kind='contradiction', result='UNCERTAIN'))
        r = self.run_review()['report']
        self.assertEqual(set(r['blockers']), {'A', 'B', 'C'})
        self.assertIn('TECT_DEPENDENCY_OR_SCOPE_BLOCKED', r['blockers']['A'])
        self.assertIn('CONTESTED_OR_FAILED_EVIDENCE', r['blockers']['C'])

    def test_revocation(self):
        event = {'claim': 'A', 'evidence_sha256': self.model['evidence']['A']['sha256'],
                 'known_at': NOW, 'kind': 'REVOKED'}
        r = self.run_review([event])['report']
        self.assertIn('TEMPORALLY_UNAVAILABLE', r['blockers']['A'])
        self.assertEqual(r['projection']['snapshot']['affected_claims'], ['A', 'G'])

    def test_scope_window_and_version(self):
        self.model['evidence']['A']['expires_at'] = '2026-12-02T00:00:00Z'
        self.bind['B']['claim_version'] = 2
        r = self.run_review()['report']
        self.assertIn('VALIDATION_RECORD_MISMATCH', r['blockers']['A'])
        self.assertIn('CLAIM_SCOPE_OR_VERSION_MISMATCH', r['blockers']['B'])

    def test_invalid_dependencies(self):
        self.reg['claims'][0]['dependencies'] = ['A']
        with self.assertRaisesRegex(ValueError, 'Invalid or over-budget'):
            self.run_review()


if __name__ == '__main__':
    unittest.main()
