"""Manual REMETHEON pilot scope and unit-economics preview. Never authorizes work."""
import argparse
import json
from pathlib import Path

import commercial_pilot as pilot

DEFAULT = {
    "schema": 1, "price_cents": 75000, "labor_minutes": 240,
    "labor_hourly_cents": 5000, "compute_cents": 2500,
    "other_cost_cents": 0, "allocated_overhead_cents": 5000,
    "fee_bps": 290, "fee_fixed_cents": 30, "minimum_margin_bps": 4000,
}
LIMITS = {"price_cents": 10000000, "labor_minutes": 60000,
          "labor_hourly_cents": 1000000, "compute_cents": 10000000,
          "other_cost_cents": 10000000, "allocated_overhead_cents": 10000000,
          "fee_bps": 10000, "fee_fixed_cents": 100000,
          "minimum_margin_bps": 10000}


def evaluate(data):
    if not isinstance(data, dict) or set(data) != set(DEFAULT):
        raise ValueError("Expected exact scenario fields; no customer records")
    if type(data["schema"]) is not int or data["schema"] != 1:
        raise ValueError("Unsupported scenario schema")
    for key, cap in LIMITS.items():
        if type(data[key]) is not int or not 0 <= data[key] <= cap:
            raise ValueError("Invalid bounded integer: " + key)
    if data["price_cents"] == 0:
        raise ValueError("Price must be positive")
    price = data["price_cents"]
    labor = (data["labor_minutes"] * data["labor_hourly_cents"] + 59) // 60
    fee = (price * data["fee_bps"] + 5000) // 10000 + data["fee_fixed_cents"]
    direct = labor + data["compute_cents"] + data["other_cost_cents"] + fee
    modeled_cost = direct + data["allocated_overhead_cents"]
    surplus = price - modeled_cost
    blockers = []
    if data["labor_minutes"] > 240:
        blockers.append("LABOR_EXCEEDS_PROPOSED_4_HOUR_LIMIT")
    if data["compute_cents"] > 2500:
        blockers.append("COMPUTE_EXCEEDS_PROPOSED_25_USD_LIMIT")
    if surplus * 10000 < price * data["minimum_margin_bps"]:
        blockers.append("BELOW_ASSUMED_MARGIN_FLOOR")
    return {"schema": "pilot-scope-preview/1", "kind": "SCENARIO_ONLY",
            "inputs": dict(data), "labor_cents": labor, "payment_fee_cents": fee,
            "direct_cost_cents": direct, "modeled_cost_cents": modeled_cost,
            "contribution_before_overhead_cents": price - direct,
            "modeled_surplus_before_tax_cents": surplus,
            "modeled_surplus_bps": surplus * 10000 // price,
            "scenario_blockers": blockers,
            "disposition": "RESCOPE" if blockers else "WITHIN_MODELED_LIMITS_ONLY",
            "outstanding_real_checks": ["buyer_problem_and_scope", "input_rights_and_privacy",
                "trusted_environment_and_isolation", "measured_cost_and_capacity",
                "terms_and_acceptance", "independent_review", "explicit_operator_approval"],
            "customer_acceptance": False, "commercial_gates_closed": 0,
            "payment_authorized": False, "spending_authorized": False,
            "execution_authorized": False,
            "scope": "Hypothetical one-pilot economics; no actual costs, taxes, refunds, demand or profit established."}


def build(data):
    report = evaluate(data)
    return {"report": report, "sha256": pilot.digest(report)}


def replay(bundle):
    if not isinstance(bundle, dict) or set(bundle) != {"report", "sha256"}:
        return False
    try:
        return pilot.canonical(bundle) == pilot.canonical(build(bundle["report"]["inputs"]))
    except (ValueError, TypeError, KeyError, RecursionError):
        return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--scenario", type=Path)
    group.add_argument("--replay", type=Path)
    args = p.parse_args()
    try:
        if args.replay:
            if not replay(json.loads(pilot.read_bounded(args.replay), object_pairs_hook=pilot.unique)):
                raise ValueError("Scenario did not reproduce")
            print("REPLAY_PASS (scenario only)")
        else:
            data = json.loads(pilot.read_bounded(args.scenario), object_pairs_hook=pilot.unique) if args.scenario else DEFAULT
            print(json.dumps(build(data), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        p.exit(1, "SCOPE_FAIL: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
