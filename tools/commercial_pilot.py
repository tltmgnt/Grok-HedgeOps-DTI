"""Manual cross-repository synthetic reproducibility pilot; standard library only."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
from importlib.util import module_from_spec, spec_from_file_location

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "mathos_demo": ("commercialization/demo.py", "b822ac21138ffa05de8d440bb677600dfe88f36a55af509d8cdd967614a7477b"),
    "mathos_readiness": ("commercialization/readiness.py", "cac2ec2f3c7c612cd671be157adc8cccdfa6d5dab728b8f4f43f6df068c96f5d"),
    "hedgeops_policy": ("market_regime_policy.py", "3e049edca36a70b2a9d9d073559cda14849d4a00bbecc781a6d0d79b4d563453"),
}
MAX_BYTES = 256 * 1024


def read_bounded(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Input exceeds local size limit")
    return data


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate report key: " + key)
        result[key] = value
    return result


def load_pinned(root, name):
    relative, expected = PINS[name]
    source = read_bounded(Path(root) / relative)
    if hashlib.sha256(source).hexdigest() != expected:
        raise ValueError("Source pin mismatch: " + name)
    # Only import shipped implementation files. The operator's checkout is data.
    shipped = ROOT / "tools" / "_reviewed" / relative
    if name == "hedgeops_policy":
        shipped = ROOT / "market_regime_policy.py"
    module_name = "_commercial_pilot_" + name
    spec = spec_from_file_location(module_name, shipped)
    module = module_from_spec(spec)
    previous = sys.modules.get(module_name)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        if previous is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous
    return module


def build(mathos_root, hedgeops_root=ROOT):
    demo = load_pinned(mathos_root, "mathos_demo")
    readiness = load_pinned(mathos_root, "mathos_readiness")
    policy = load_pinned(hedgeops_root, "hedgeops_policy")
    sample = demo.build_report()
    if demo.replay(sample) is not True:
        raise ValueError("Native MathOS demo did not replay")
    cases = []
    for label in ("BULL", "NEUTRAL", "BEAR", "invalid", None):
        decision = asdict(policy.decide_regime(label, evidence_verified=False))
        if decision["regime"] != "UNKNOWN" or decision["execution_authorized"] is not False:
            raise ValueError("HedgeOps missing-evidence control failed")
        cases.append({"asserted_label": label, "evidence_verified": False, "decision": decision})
    # Reuse the MathOS business dependency model, without closing any real gate.
    inputs = {"schema_version": 1,
              "gates": {name: {"status": "open", "evidence_ref": ""} for name in sorted(readiness.GATES)},
              "financial_model": {"mode": "scenario", "projects": 0, "price_cents": 75000,
                                  "fixed_cents": 0, "labor_per_project_cents": 20000,
                                  "compute_per_project_cents": 2500, "other_per_project_cents": 0,
                                  "fee_bps": 290, "fee_fixed_cents": 30, "refunds_cents": 0,
                                  "tax_reserve_cents": 0}}
    gaps = readiness.analyze(inputs)
    if gaps["documented_routes"] or gaps["self_funding"] != "NOT_DEMONSTRATED":
        raise ValueError("Synthetic evidence cannot close a commercial route")
    payload = {"schema": "cross-repo-pilot/1", "kind": "SYNTHETIC_ONLY",
               "sources": {key: {"path": path, "sha256": sha} for key, (path, sha) in PINS.items()},
               "mathos_demo": sample, "hedgeops_missing_evidence_controls": cases,
               "commercial_inputs": inputs, "commercial_gap_report": gaps,
               "customer_acceptance": False, "mathematical_certification": False,
               "execution_authorized": False, "spending_authorized": False,
               "scope": "Fixed local synthetic cases; no customer evidence, market prediction, revenue or independent certification."}
    return {"report": payload, "sha256": digest(payload)}


def replay(bundle, mathos_root, hedgeops_root=ROOT):
    return canonical(bundle) == canonical(build(mathos_root, hedgeops_root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mathos", required=True, type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    try:
        if args.replay:
            bundle = json.loads(read_bounded(args.replay), object_pairs_hook=unique)
            if not replay(bundle, args.mathos):
                raise ValueError("Report did not reproduce")
            print("REPLAY_PASS (synthetic scope only)")
        else:
            print(json.dumps(build(args.mathos), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        parser.exit(1, "PILOT_FAIL: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
