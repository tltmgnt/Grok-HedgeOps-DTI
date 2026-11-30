"""Replay boundary tests, using the real native engine when explicitly available."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / "tools" / "tga_workbench.py"
spec = importlib.util.spec_from_file_location("tga_workbench", SOURCE)
workbench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(workbench)


class ReportTypeTests(unittest.TestCase):
    def test_numeric_boolean_substitution_rejected(self):
        expected = {"execution_authorized": False, "packet": {"count": 1}}
        for altered in ({"execution_authorized": 0, "packet": {"count": 1}},
                        {"execution_authorized": False, "packet": {"count": True}},
                        {"execution_authorized": False, "packet": {"count": 1.0}}):
            with self.subTest(altered=altered), patch.object(workbench, "analyze", return_value=expected):
                with self.assertRaisesRegex(ValueError, "modified"):
                    workbench.verify({}, altered, None)

    def test_nonfinite_rejected(self):
        with patch.object(workbench, "analyze", return_value={"x": 1}):
            with self.assertRaises(ValueError):
                workbench.verify({}, {"x": float("nan")}, None)


@unittest.skipUnless(os.environ.get("MATHOS_CHECKOUT"), "Set MATHOS_CHECKOUT to trusted native source")
class NativeReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The explicit path is trusted by the operator; this test does not test the checkout loader.
        root = Path(os.environ["MATHOS_CHECKOUT"]).resolve()
        sys.path.insert(0, str(root))
        cls.addClassCleanup(sys.path.remove, str(root))
        from mathos.proof_analysis import gap_analysis, tga_level6, tga_engine
        from mathos import tga_theorem
        cls.engine = (gap_analysis, tga_level6, tga_engine, tga_theorem)
        for module in cls.engine:
            if not Path(module.__file__).resolve().is_relative_to(root):
                raise ValueError("Unexpected native module location")

    def test_all_seven_presets_replay_and_reject_type_changes(self):
        models = workbench.presets(self.engine)
        self.assertEqual(len(models), 7)
        for name, model in models.items():
            with self.subTest(name=name):
                result = workbench.analyze(model, self.engine)
                submitted = json.loads(json.dumps(result, sort_keys=True))
                self.assertTrue(workbench.verify(model, submitted, self.engine)["replay"]["reproduced"])
                for change in ("outer", "inner"):
                    bad = copy.deepcopy(submitted)
                    if change == "outer":
                        bad["execution_authorized"] = 0
                    else:
                        bad["packet"]["level_6_certified"] = 0
                    with self.assertRaisesRegex(ValueError, "modified"):
                        workbench.verify(model, bad, self.engine)


if __name__ == "__main__":
    unittest.main()
