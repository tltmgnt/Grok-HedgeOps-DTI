"""Pinned-source loading tests with real local Git fixture and native source."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import tga_workbench as w


@unittest.skipUnless(os.environ.get('MATHOS_CHECKOUT'), 'Set MATHOS_CHECKOUT to pinned native source')
class SourceTrustTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        source = Path(os.environ['MATHOS_CHECKOUT'])
        for _, name, _, _ in w.NATIVE_SOURCES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, path)
        (self.root / '.gitignore').write_text('__pycache__/\n/mathos/proof_analysis/gap_analysis/\n')
        self.git('init', '-q')
        self.git('add', '.')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture')
        self.revision = self.git('rev-parse', 'HEAD')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], text=True).strip()

    def load(self):
        with patch.object(w, 'MATHOS_REVISION', self.revision):
            return w.load_mathos(self.root)

    def test_real_checkout_guard_and_native_replay(self):
        with self.assertRaisesRegex(ValueError, 'documented MathOS revision'):
            w.load_mathos(self.root)
        engine = self.load()
        self.assertEqual(len(w.presets(engine)), 7)
        for model in w.presets(engine).values():
            report = w.analyze(model, engine)
            self.assertTrue(w.verify(model, report, engine)['replay']['reproduced'])

    def test_ignored_shadow_package_not_executed(self):
        shadow = self.root / 'mathos/proof_analysis/gap_analysis/__init__.py'
        shadow.parent.mkdir()
        shadow.write_text('raise RuntimeError("ignored shadow executed")\n')
        self.assertEqual(self.git('status', '--porcelain', '--untracked-files=all', '--', 'mathos'), '')
        engine = self.load()
        self.assertEqual(len(w.presets(engine)), 7)
        self.assertTrue(engine[0].__file__.endswith('/gap_analysis.py'))

    def test_fingerprint_mismatch_even_if_git_status_hidden(self):
        name = 'mathos/tga_theorem.py'
        self.git('update-index', '--assume-unchanged', name)
        with (self.root / name).open('a') as f:
            f.write('\n# changed\n')
        self.assertEqual(self.git('status', '--porcelain', '--', 'mathos'), '')
        before = set(sys.modules)
        with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
            self.load()
        self.assertFalse({x for x in set(sys.modules)-before if x.startswith('_hedgeops_mathos_')})

    def test_symlink_source_rejected(self):
        path = self.root / 'mathos/tga_theorem.py'
        copy = self.root / 'copy.py'
        path.rename(copy)
        path.symlink_to(copy)
        with self.assertRaisesRegex(ValueError, 'Unexpected native source path'):
            w.load_verified_sources(self.root)

    def test_private_namespace_preserves_existing_imports(self):
        before = list(sys.path)
        existing = {k: v for k, v in sys.modules.items() if k == 'mathos' or k.startswith('mathos.')}
        first, second = self.load(), self.load()
        self.assertEqual(sys.path, before)
        self.assertIsNot(first[0], second[0])
        self.assertEqual({k: v for k, v in sys.modules.items() if k == 'mathos' or k.startswith('mathos.')}, existing)
        self.assertEqual(first[0].__package__.split('.')[0], first[1].__package__.split('.')[0])
        self.assertEqual(len(w.presets(second)), 7)

    def test_dirty_checkout_still_rejected(self):
        (self.root / 'mathos/new.py').write_text('# untracked\n')
        with self.assertRaisesRegex(ValueError, 'source tree must be clean'):
            self.load()


if __name__ == '__main__':
    unittest.main()
