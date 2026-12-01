"""Local, evidence-labelled commercialization readiness model. No network or payment actions."""
import argparse
import itertools
import json
from pathlib import Path

COMMON = {"offer", "buyer", "payment", "accepted_delivery", "governance", "cost_measurement", "positive_margin"}
ROUTES = {
    "paid_pilot": COMMON | {"pilot_sample"},
    "subscription": COMMON | {"hosted_product", "isolated_compute", "renewal"},
    "institutional": COMMON | {"institutional_contract", "external_review"},
}
GATES = set.union(*ROUTES.values())


def integer(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer")
    return value


def minimal(sets):
    unique = {frozenset(s) for s in sets}
    return sorted([s for s in unique if not any(t < s for t in unique)],
                  key=lambda s: (len(s), sorted(s)))


def analyze(data):
    if data.get("schema_version") != 1:
        raise ValueError("unsupported schema_version")
    gates = data.get("gates", {})
    if set(gates) != GATES:
        raise ValueError("gate identifiers must exactly match the model")
    closed = set()
    for name, gate in gates.items():
        status = gate.get("status")
        if status not in {"open", "documented"}:
            raise ValueError(f"invalid status: {name}")
        if status == "documented":
            if not isinstance(gate.get("evidence_ref"), str) or not gate["evidence_ref"].strip():
                raise ValueError(f"evidence_ref required: {name}")
            closed.add(name)
    remaining = {name: required - closed for name, required in ROUTES.items()}
    completions = minimal(remaining.values())
    blockers = [] if any(not s for s in completions) else minimal(itertools.product(*completions))
    f = data["financial_model"]
    mode = f["mode"]
    if mode not in {"scenario", "operator_reported_actual"}:
        raise ValueError("invalid financial mode")
    fields = ("projects", "price_cents", "fixed_cents", "labor_per_project_cents",
              "compute_per_project_cents", "other_per_project_cents", "fee_bps",
              "fee_fixed_cents", "refunds_cents", "tax_reserve_cents")
    v = {k: integer(f[k], k) for k in fields}
    if v["fee_bps"] > 10000:
        raise ValueError("fee_bps exceeds 10000")
    if mode == "operator_reported_actual" and not str(f.get("evidence_ref", "")).strip():
        raise ValueError("actual financial inputs require an evidence reference")
    n = v["projects"]
    gross = n * v["price_cents"]
    # Round per transaction, half up, using integer cents.
    fee = (v["price_cents"] * v["fee_bps"] + 5000) // 10000 + v["fee_fixed_cents"]
    unit_cost = v["labor_per_project_cents"] + v["compute_per_project_cents"] + v["other_per_project_cents"] + fee
    contribution = v["price_cents"] - unit_cost
    overhead = v["fixed_cents"] + v["refunds_cents"] + v["tax_reserve_cents"]
    surplus = gross - n * unit_cost - overhead
    breakeven = (overhead + contribution - 1) // contribution if contribution > 0 else None
    return {
        "model_status": "OPERATOR_REPORTED_NOT_INDEPENDENTLY_VERIFIED",
        "route_open_obligations": {k: sorted(s) for k, s in remaining.items()},
        "minimal_completion_sets": [sorted(s) for s in completions],
        "minimal_blocking_sets": [sorted(s) for s in blockers],
        "documented_routes": [k for k, s in remaining.items() if not s],
        "financial_mode": mode,
        "gross_revenue_cents": gross,
        "total_expense_and_reserve_cents": n * unit_cost + overhead,
        "surplus_after_modeled_reserve_cents": surplus,
        "contribution_per_project_cents": contribution,
        "break_even_projects": breakeven,
        "self_funding": "NOT_DEMONSTRATED",
        "note": "Scenario or operator-reported inputs are not proof of sustained profitability. Reconcile actual cash, obligations and consecutive months separately.",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    args = p.parse_args()
    print(json.dumps(analyze(json.loads(args.input.read_text(encoding="utf-8"))), indent=2))


if __name__ == "__main__":
    main()
