"""Offline regression coverage for the commercial review handoff."""
import copy
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import commercial_review as review


class OracleTests(unittest.TestCase):
    def test_alternative_routes(self):
        routes = {"ab": {"a", "b"}, "c": {"c"}}
        report = {"minimal_completion_sets": [["c"], ["a", "b"]],
                  "minimal_blocking_sets": [["a", "c"], ["b", "c"]],
                  "route_open_obligations": {"ab": ["a", "b"], "c": ["c"]}}
        self.assertEqual(review.oracle(routes, report)["assignments_checked"], 8)
        for key in ("minimal_completion_sets", "minimal_blocking_sets", "route_open_obligations"):
            bad = copy.deepcopy(report)
            bad[key] = []
            with self.assertRaises(ValueError):
                review.oracle(routes, bad)

    def test_oracle_budget(self):
        with self.assertRaises(ValueError):
            review.oracle({"large": {str(x) for x in range(17)}}, {})

    def test_preparation_does_not_promote_approval(self):
        rows = {r["id"]: r for r in review.preparation()}
        self.assertEqual(rows["pilot_approval"]["state"], "BLOCKED")
        self.assertEqual(rows["buyer_problem"]["state"], "READY_FOR_MANUAL_WORK")
        self.assertEqual(rows["pilot_scope"]["unmet_prerequisites"], ["buyer_problem", "cost_cap", "privacy_ip"])


@unittest.skipUnless(os.environ.get("MATHOS_CHECKOUT"), "Set MATHOS_CHECKOUT")
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["MATHOS_CHECKOUT"])
        cls.bundle = review.build(cls.root)

    def test_native_oracle_and_priorities(self):
        r = self.bundle["report"]
        self.assertEqual(r["oracle"]["assignments_checked"], 8192)
        self.assertEqual([x["open_count"] for x in r["routes"]], [8, 9, 10])
        self.assertEqual(len(r["common_obligations"]), 7)
        self.assertEqual(len(r["minimal_blocking_sets"]), 13)
        self.assertEqual(r["commercial_gates_closed"], 0)
        for key in ("customer_acceptance", "independent_review", "spending_authorized", "execution_authorized", "mathematical_certification"):
            self.assertIs(r[key], False)

    def test_replay_rejects_rehashed_false_gate(self):
        self.assertTrue(review.replay(self.bundle, self.root))
        bad = copy.deepcopy(self.bundle)
        bad["report"]["commercial_gates_closed"] = 13
        bad["sha256"] = review.pilot.digest(bad["report"])
        self.assertFalse(review.replay(bad, self.root))

    def test_markdown_scope(self):
        text = review.markdown(self.bundle)
        self.assertIn("8192 assignments", text)
        self.assertIn("all gates remain open", text)
        self.assertIn(self.bundle["sha256"], text)
        self.assertIn("No purchase", text)


if __name__ == "__main__":
    unittest.main()
