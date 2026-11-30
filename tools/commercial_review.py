"""Offline commercial gap oracle and synthetic review handoff. No execution authority."""
import argparse
import json
from pathlib import Path

import commercial_pilot as pilot

# Author-modelled preparation dependencies; not commercial acceptance gates.
TASKS = {
    "sample_replay": ((), "Reproduce the pinned synthetic pilot"),
    "gap_oracle": (("sample_replay",), "Independently check all finite commercial gate assignments"),
    "review_handoff": (("gap_oracle",), "Generate a readable, replay-bound review packet"),
    "full_checkout": ((), "Verify installation and relevant suites in full trusted checkouts"),
    "buyer_problem": ((), "Document a prospective buyer's concrete reproducibility problem"),
    "privacy_ip": ((), "Review ownership, license, privacy and input handling"),
    "cost_cap": ((), "Measure actual labor/compute and agree an explicit cost ceiling"),
    "pilot_scope": (("buyer_problem", "privacy_ip", "cost_cap", "review_handoff"), "Agree scope, baseline, acceptance and terms"),
    "independent_review": (("full_checkout", "review_handoff"), "Obtain attributable independent technical review"),
    "pilot_approval": (("pilot_scope", "independent_review"), "Obtain explicit operator approval before delivery or spending"),
}


def oracle(routes, report):
    """Separate truth-table calculation of exact monotone completion/blocking sets."""
    if not routes or any(not r for r in routes.values()):
        raise ValueError("Expected nonempty baseline routes")
    leaves = sorted(set().union(*routes.values()))
    if len(leaves) > 16:
        raise ValueError("Commercial oracle limited to 16 gates")
    indexes = {name: 1 << i for i, name in enumerate(leaves)}
    masks = [sum(indexes[n] for n in route) for route in routes.values()]
    total = 1 << len(leaves)
    # Mark every superset of each route mask. This still constructs the full
    # truth table, independently of the native completion/blocking algorithm.
    viable = bytearray(total)
    for mask in masks:
        free = (total - 1) ^ mask
        subset = free
        while True:
            viable[mask | subset] = 1
            if subset == 0:
                break
            subset = (subset - 1) & free
    blocks = bytearray(1 - viable[(total - 1) ^ bits] for bits in range(total))

    def minimal_sets(values):
        result = []
        for bits, value in enumerate(values):
            if not value:
                continue
            remaining = bits
            while remaining:
                bit = remaining & -remaining
                if values[bits ^ bit]:
                    break
                remaining ^= bit
            else:
                result.append([n for n in leaves if bits & indexes[n]])
        return sorted(result, key=lambda s: (len(s), s))

    for key, expected in (("minimal_completion_sets", minimal_sets(viable)),
                          ("minimal_blocking_sets", minimal_sets(blocks))):
        if sorted(report[key], key=lambda s: (len(s), s)) != expected:
            raise ValueError("Commercial gap oracle mismatch: " + key)
    if report["route_open_obligations"] != {k: sorted(v) for k, v in routes.items()}:
        raise ValueError("Commercial route mismatch")
    return {"status": "PASS", "assignments_checked": total, "gates": len(leaves),
            "scope": "Authored monotone Boolean commercial model only"}


def preparation():
    # These three statuses describe the generated synthetic packet, not outside review.
    complete = {"sample_replay", "gap_oracle", "review_handoff"}
    rows = []
    for key, (deps, label) in TASKS.items():
        pending = sorted(set(deps) - complete)
        rows.append({"id": key, "task": label, "depends_on": list(deps),
                     "state": "SYNTHETIC_DELIVERABLE" if key in complete else
                              "BLOCKED" if pending else "READY_FOR_MANUAL_WORK",
                     "unmet_prerequisites": pending})
    return rows


def build(mathos_root, hedgeops_root=pilot.ROOT):
    source = pilot.build(mathos_root, hedgeops_root)
    if not pilot.replay(source, mathos_root, hedgeops_root):
        raise ValueError("Native pilot replay failed")
    native = pilot.load_pinned(mathos_root, "mathos_readiness")
    gaps = source["report"]["commercial_gap_report"]
    if any(g["status"] != "open" for g in source["report"]["commercial_inputs"]["gates"].values()):
        raise ValueError("Synthetic packet cannot close business gates")
    check = oracle(native.ROUTES, gaps)
    common = sorted(set.intersection(*(set(s) for s in gaps["minimal_completion_sets"])))
    routes = sorted(({"id": k, "open_count": len(v), "obligations": v}
                     for k, v in gaps["route_open_obligations"].items()),
                    key=lambda r: (r["open_count"], r["id"]))
    report = {"schema": "commercial-review/1", "kind": "SYNTHETIC_ONLY",
              "pilot_sha256": source["sha256"], "pilot": source,
              "oracle": check, "routes": routes, "common_obligations": common,
              "minimal_blocking_sets": gaps["minimal_blocking_sets"],
              "preparation": preparation(), "preferred_initial_route": "paid_pilot",
              "preference_basis": "Manual scoped pilot avoids required hosted platform; buyer demand and economics unverified.",
              "commercial_gates_closed": 0, "customer_acceptance": False,
              "independent_review": False, "spending_authorized": False,
              "execution_authorized": False, "mathematical_certification": False}
    return {"report": report, "sha256": pilot.digest(report)}


def replay(bundle, mathos_root, hedgeops_root=pilot.ROOT):
    return pilot.canonical(bundle) == pilot.canonical(build(mathos_root, hedgeops_root))


def markdown(bundle):
    r = bundle["report"]
    lines = ["# Commercial pilot — synthetic review handoff", "",
             "**Scope:** fixed synthetic reproducibility demonstration; no customer results, certification, revenue or trading authority.", "",
             "## Evidence", "", f"- Native pilot fingerprint: `{r['pilot_sha256']}`",
             f"- Review packet fingerprint: `{bundle['sha256']}`",
             f"- Independent finite business-model oracle: {r['oracle']['status']}; {r['oracle']['assignments_checked']} assignments.",
             "- Native MathOS controls and HedgeOps abstention checks are included in the JSON packet.", "",
             "## Commercial routes (all gates remain open)", "", "| Route | Open obligations |", "|---|---:|"]
    lines.extend(f"| {x['id']} | {x['open_count']} |" for x in r["routes"])
    lines += ["", "Shared obligations: " + ", ".join(r["common_obligations"]) + ".", "",
              "Preferred starting hypothesis: scoped paid pilot. " + r["preference_basis"], "",
              "## Manual preparation dependency register", "", "| Task | State | Unmet prerequisites |", "|---|---|---|"]
    lines.extend(f"| {x['task']} | {x['state']} | {', '.join(x['unmet_prerequisites']) or 'None'} |" for x in r["preparation"])
    lines += ["", "No purchase, customer contact, deployment, payment or spending is authorized by this report.",
              "Counts are model-relative; no product rating or actual overhead measurement is implied.", ""]
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mathos", required=True, type=Path)
    p.add_argument("--replay", type=Path)
    p.add_argument("--markdown", action="store_true")
    a = p.parse_args()
    try:
        if a.replay:
            bundle = json.loads(pilot.read_bounded(a.replay), object_pairs_hook=pilot.unique)
            if not replay(bundle, a.mathos):
                raise ValueError("Review packet did not reproduce")
            print("REPLAY_PASS (synthetic scope only)")
        else:
            bundle = build(a.mathos)
            print(markdown(bundle) if a.markdown else json.dumps(bundle, indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        p.exit(1, "REVIEW_FAIL: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
