"""Manual tests; no network, API credentials or hosted runner required."""
import importlib.util
import os
from pathlib import Path
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "tools" / "tga_workbench.py"
spec = importlib.util.spec_from_file_location("tga_workbench", SOURCE)
workbench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(workbench)


class LocalTests(unittest.TestCase):
    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            workbench.unique([("x", 1), ("x", 2)])

    def test_three_tabs_and_local_endpoints(self):
        page = workbench.PAGE.read_text()
        self.assertEqual(page.count('role="tabpanel"'), 3)
        for tab in ("map", "gaps", "verify"):
            self.assertIn('id="tab-' + tab + '"', page)
        self.assertNotIn("https://", page)


@unittest.skipUnless(os.environ.get("MATHOS_CHECKOUT"), "Set MATHOS_CHECKOUT to the pinned local checkout")
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = workbench.load_mathos(os.environ["MATHOS_CHECKOUT"])

    def model(self):
        return {"schema": 1, "goal": "T", "claims": {
            "A": {"state": "open", "routes": []},
            "B": {"state": "open", "routes": []},
            "C": {"state": "open", "routes": []},
            "T": {"state": "derived", "routes": [["A", "B"], ["C"]]},
        }}

    def test_exact_sets_and_replay(self):
        model = self.model()
        r = workbench.analyze(model, self.engine)
        self.assertEqual({frozenset(x) for x in r["packet"]["minimal_completion_sets"]},
                         {frozenset(("A", "B")), frozenset(("C",))})
        self.assertEqual({frozenset(x) for x in r["packet"]["minimal_blocking_sets"]},
                         {frozenset(("A", "C")), frozenset(("B", "C"))})
        self.assertEqual(r["packet"]["finite_oracle"]["assignments_checked"], 8)
        self.assertTrue(workbench.verify(model, r, self.engine)["replay"]["reproduced"])
        self.assertFalse(r["execution_authorized"])

    def test_tamper_and_stale_report(self):
        model = self.model()
        r = workbench.analyze(model, self.engine)
        changed = self.model()
        changed["claims"]["A"]["label"] = "Changed"
        with self.assertRaises(ValueError):
            workbench.verify(changed, r, self.engine)
        r["packet"]["minimal_completion_sets"] = [[]]
        with self.assertRaises(ValueError):
            workbench.verify(model, r, self.engine)

    def test_invalid_graph_and_budget(self):
        model = self.model()
        model["claims"]["T"]["routes"] = [["T"]]
        with self.assertRaises(ValueError):
            workbench.analyze(model, self.engine)
        model["claims"]["T"]["routes"] = [["missing"]]
        with self.assertRaises(ValueError):
            workbench.analyze(model, self.engine)
        model = self.model()
        for i in range(8):
            model["claims"]["X" + str(i)] = {"state": "open", "routes": []}
        with self.assertRaises(ValueError):
            workbench.analyze(model, self.engine)

    def test_all_native_presets(self):
        self.assertEqual(len(workbench.presets(self.engine)), 7)
        for model in workbench.presets(self.engine).values():
            r = workbench.analyze(model, self.engine)
            self.assertEqual(r["packet"]["finite_oracle"]["status"], "PASS")
            self.assertTrue(workbench.verify(model, r, self.engine)["replay"]["reproduced"])


if __name__ == "__main__":
    unittest.main()
