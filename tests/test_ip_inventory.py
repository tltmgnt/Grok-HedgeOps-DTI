"""Offline tests for scoped Git-tree inventory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import ip_inventory as inv


class InventoryTests(unittest.TestCase):
    def test_classification(self):
        for path, category in [('LICENSE', 'license_notice'), ('a/NOTICE.txt', 'license_notice'),
                               ('requirements-dev.in', 'requirements'), ('a/pyproject.toml', 'other_manifest'),
                               ('docs/a.docx', 'asset'), ('.github/workflows/a.yml', 'workflow_active'),
                               ('.github/workflows-paused/a.yaml', 'workflow_paused'), ('src/code.py', None)]:
            self.assertEqual(inv.classify(path), category)

    def test_ranges_and_markers(self):
        r = inv.requirements('Open_AI>=1.68.0,<3\nhttpcore2==2.14.0 ; python_version < "3.11"\n')
        self.assertEqual(r['declarations'][0]['name'], 'open-ai')
        self.assertEqual(r['declarations'][0]['constraint'], '>=1.68.0,<3')
        self.assertFalse(r['declarations'][0]['exact_pin'])
        self.assertTrue(r['declarations'][1]['exact_pin'])
        self.assertTrue(r['declarations'][1]['conditional'])

    def test_hash_continuation(self):
        line = 'httpx==0.28.1 \\\n    --hash=sha256:' + 'a'*64 + ' \\\n    --hash=sha256:' + 'b'*64 + '\n'
        r = inv.requirements(line)
        self.assertEqual(r['declarations'][0]['declared_sha256_count'], 2)
        self.assertEqual(r['unresolved'], [])

    def test_unresolved_and_secret_not_echoed(self):
        r = inv.requirements('-r requirements.in\nname @ https://token@example.org/a\n--index-url https://secret.example\nfoo==1.*\nbad \\\n')
        self.assertEqual(len(r['unresolved']), 4)
        self.assertFalse(r['declarations'][0]['exact_pin'])
        self.assertNotIn('secret', json.dumps(r))
        self.assertNotIn('token', json.dumps(r))

    def test_committed_tree_only_and_no_clearance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def g(*args):
                return subprocess.check_output(['git', '-C', tmp, *args], stderr=subprocess.STDOUT)
            g('init', '-q')
            for path, content in [('LICENSE', 'Apache example'), ('requirements.txt', 'openai>=1.68.0,<3\n'),
                                  ('docs/asset.docx', 'not executed'), ('.github/workflows-paused/a.yml', 'not executed')]:
                p = root / path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content)
            (root / 'requirements-link.txt').symlink_to('requirements.txt')
            g('add', '.')
            g('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture')
            first = inv.inventory(root)
            (root / 'requirements.txt').write_text('modified==99')
            (root / 'requirements-other.txt').write_text('untracked==1')
            self.assertEqual(first, inv.inventory(root))
            r = first['report']
            self.assertEqual(r['tracked_entries'], 5)
            self.assertEqual(len(r['special_entries']), 1)
            self.assertEqual(len(r['entries']), 4)
            for key in ('license_clearance', 'vulnerability_clearance', 'ownership_verified', 'distribution_authorized'):
                self.assertIs(r[key], False)


if __name__ == '__main__':
    unittest.main()
