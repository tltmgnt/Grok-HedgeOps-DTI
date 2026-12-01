"""Synthetic scoped verification demonstration; never executes customer code."""
import argparse
import hashlib
import json
from pathlib import Path

LIMIT = 10000


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def sha256(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def evaluate(n, mutant=False):
    if type(n) is not int or not 1 <= n <= LIMIT:
        raise ValueError("n must be an integer between 1 and 10000")
    observed = sum(2 * k - 1 + int(mutant) for k in range(1, n + 1))
    expected = n * n
    return {"n": n, "observed": observed, "expected": expected, "match": observed == expected}


def build_report():
    inputs = [1, 2, 5, 10, 100, 1000]
    positive = [evaluate(n) for n in inputs]
    negative = [evaluate(n, mutant=True) for n in inputs]
    payload = {
        "schema_version": 1,
        "kind": "SYNTHETIC_DEMONSTRATION_NOT_CUSTOMER_EVIDENCE",
        "claim": "Sum of first n odd positive integers equals n squared",
        "inputs": inputs,
        "positive_cases": positive,
        "negative_control_cases": negative,
        "outcome": "PASS" if all(c["match"] for c in positive) and not any(c["match"] for c in negative) else "FAIL",
        "limitations": [
            "Only listed finite cases were evaluated.",
            "No universal theorem, novel result, external certification or customer acceptance is established.",
            "SHA-256 binds content; it does not authenticate an author.",
        ],
    }
    return {"report": payload, "sha256": sha256(payload)}


def replay(bundle):
    if not isinstance(bundle, dict) or set(bundle) != {"report", "sha256"}:
        return False
    return bundle["sha256"] == sha256(bundle["report"]) and bundle == build_report() and bundle["report"]["outcome"] == "PASS"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--replay", type=Path)
    args = p.parse_args()
    if args.replay:
        try:
            ok = replay(json.loads(args.replay.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            ok = False
        print("REPLAY_PASS" if ok else "REPLAY_FAIL")
        raise SystemExit(0 if ok else 1)
    report = build_report()
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(0 if report["report"]["outcome"] == "PASS" else 1)


if __name__ == "__main__":
    main()
