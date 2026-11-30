"""Offline pilot economics and authorization boundary tests."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pilot_scope as scope


class ScopeTests(unittest.TestCase):
    def test_default_economics(self):
        r = scope.evaluate(scope.DEFAULT)
        self.assertEqual(r["labor_cents"], 20000)
        self.assertEqual(r["payment_fee_cents"], 2205)
        self.assertEqual(r["direct_cost_cents"], 24705)
        self.assertEqual(r["modeled_cost_cents"], 29705)
        self.assertEqual(r["modeled_surplus_before_tax_cents"], 45295)
        self.assertEqual(r["modeled_surplus_bps"], 6039)
        self.assertEqual(r["scenario_blockers"], [])

    def test_caps_and_loss(self):
        r = scope.evaluate(dict(scope.DEFAULT, labor_minutes=600, compute_cents=50000))
        self.assertEqual(len(r["scenario_blockers"]), 3)
        self.assertEqual(r["disposition"], "RESCOPE")
        self.assertLess(r["modeled_surplus_before_tax_cents"], 0)

    def test_exact_margin_threshold(self):
        data = dict(scope.DEFAULT, price_cents=100, labor_minutes=0, compute_cents=0,
                    other_cost_cents=60, allocated_overhead_cents=0, fee_bps=0, fee_fixed_cents=0)
        self.assertEqual(scope.evaluate(data)["scenario_blockers"], [])
        self.assertIn("BELOW_ASSUMED_MARGIN_FLOOR", scope.evaluate(dict(data, other_cost_cents=61))["scenario_blockers"])

    def test_conservative_rounding(self):
        r = scope.evaluate(dict(scope.DEFAULT, labor_minutes=1, labor_hourly_cents=1, price_cents=50,
                                fee_bps=100, fee_fixed_cents=0))
        self.assertEqual(r["labor_cents"], 1)
        self.assertEqual(r["payment_fee_cents"], 1)

    def test_invalid_and_private_fields(self):
        for changes in ({"price_cents": 0}, {"labor_minutes": True}, {"compute_cents": -1},
                        {"fee_bps": 10001}, {"schema": True}, {"customer_email": "not allowed"},
                        {"other_cost_cents": 1.5}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                scope.evaluate(dict(scope.DEFAULT, **changes))

    def test_replay_and_false_authorization(self):
        bundle = scope.build(scope.DEFAULT)
        self.assertTrue(scope.replay(bundle))
        for key in ("payment_authorized", "spending_authorized", "execution_authorized", "customer_acceptance"):
            self.assertIs(bundle["report"][key], False)
            bad = copy.deepcopy(bundle)
            bad["report"][key] = True
            bad["sha256"] = scope.pilot.digest(bad["report"])
            self.assertFalse(scope.replay(bad))
        self.assertEqual(bundle["report"]["commercial_gates_closed"], 0)


if __name__ == "__main__":
    unittest.main()
