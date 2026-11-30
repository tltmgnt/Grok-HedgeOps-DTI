"""Manual native cross-repository smoke tests (no credentials or network)."""
import copy
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "tools" / "commercial_pilot.py"
spec = importlib.util.spec_from_file_location("commercial_pilot", SOURCE)
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class LocalTests(unittest.TestCase):
    def test_source_pin_rejects_modified_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "commercialization").mkdir()
            (root / "commercialization/demo.py").write_text("raise AssertionError('must not execute')")
            with self.assertRaisesRegex(ValueError, "Source pin mismatch"):
                pilot.load_pinned(root, "mathos_demo")

    def test_duplicate_and_oversize_rejected(self):
        with self.assertRaises(ValueError):
            pilot.unique([("x", 1), ("x", 2)])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "large.json"
            path.write_bytes(b" " * (pilot.MAX_BYTES + 1))
            with self.assertRaises(ValueError):
                pilot.read_bounded(path)


@unittest.skipUnless(os.environ.get("MATHOS_CHECKOUT"), "Set MATHOS_CHECKOUT")
class NativeTests(unittest.TestCase):
    def setUp(self):
        self.mathos = Path(os.environ["MATHOS_CHECKOUT"])
        self.bundle = pilot.build(self.mathos)

    def test_native_positive_negative_controls(self):
        report = self.bundle["report"]
        sample = report["mathos_demo"]["report"]
        self.assertEqual(len(sample["positive_cases"]), 6)
        self.assertTrue(all(c["match"] for c in sample["positive_cases"]))
        self.assertEqual(len(sample["negative_control_cases"]), 6)
        self.assertFalse(any(c["match"] for c in sample["negative_control_cases"]))
        cases = report["hedgeops_missing_evidence_controls"]
        self.assertEqual(len(cases), 5)
        self.assertTrue(all(c["decision"]["regime"] == "UNKNOWN" for c in cases))
        self.assertTrue(all(c["decision"]["execution_authorized"] is False for c in cases))

    def test_no_commercial_gate_promoted(self):
        report = self.bundle["report"]
        self.assertEqual(len(report["commercial_inputs"]["gates"]), 13)
        self.assertTrue(all(g["status"] == "open" for g in report["commercial_inputs"]["gates"].values()))
        self.assertEqual(report["commercial_gap_report"]["documented_routes"], [])
        self.assertEqual(len(report["commercial_gap_report"]["minimal_completion_sets"]), 3)
        self.assertEqual(report["commercial_gap_report"]["gross_revenue_cents"], 0)
        for key in ("customer_acceptance", "mathematical_certification", "execution_authorized", "spending_authorized"):
            self.assertIs(report[key], False)

    def test_exact_replay_and_rehashed_tamper(self):
        self.assertTrue(pilot.replay(self.bundle, self.mathos))
        tampered = copy.deepcopy(self.bundle)
        tampered["report"]["customer_acceptance"] = True
        tampered["sha256"] = pilot.digest(tampered["report"])
        self.assertFalse(pilot.replay(tampered, self.mathos))
        tampered = copy.deepcopy(self.bundle)
        tampered["report"]["execution_authorized"] = 0
        tampered["sha256"] = pilot.digest(tampered["report"])
        self.assertFalse(pilot.replay(tampered, self.mathos))


if __name__ == "__main__":
    unittest.main()
