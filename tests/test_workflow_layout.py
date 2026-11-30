import tempfile
import unittest
from pathlib import Path

from scripts.workflow_layout import workflow_file, workflow_paths


class WorkflowLayoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, directory, name):
        path = self.root / ".github" / directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("name: fixture\n", encoding="utf-8")
        return path

    def test_active_and_paused_are_read_without_moving_files(self):
        active = self.write("workflows", "active.yml")
        paused = self.write("workflows-paused", "paused.yaml")
        self.assertEqual(workflow_paths(self.root), (active, paused))
        self.assertEqual(workflow_file(self.root, "paused.yaml"), paused)
        self.assertFalse((active.parent / paused.name).exists())

    def test_paused_only_and_active_only(self):
        path = self.write("workflows-paused", "test.yml")
        self.assertEqual(workflow_paths(self.root), (path,))
        path.unlink()
        path = self.write("workflows", "test.yml")
        self.assertEqual(workflow_paths(self.root), (path,))

    def test_missing_or_duplicate_definition_rejected(self):
        with self.assertRaises(ValueError):
            workflow_paths(self.root)
        self.write("workflows", "test.yml")
        with self.assertRaises(ValueError):
            workflow_file(self.root, "missing.yml")
        self.write("workflows-paused", "test.yml")
        with self.assertRaises(ValueError):
            workflow_paths(self.root)

    def test_symlink_definition_rejected(self):
        active = self.write("workflows", "test.yml")
        (active.parent / "alias.yml").symlink_to(active)
        with self.assertRaises(ValueError):
            workflow_paths(self.root)
