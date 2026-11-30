"""Offline TGA/TECT register adapter; no trust or promotion authority."""
from . import strict_equal
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

from . import fingerprint, snapshot, timestamp
from .dynamic import temporal_snapshot

REPOSITORY = "tltmgnt/Grok-HedgeOps-DTI"
SUPPORTED = {"SUPPORTED", "ADVERSARIAL_TEST", "REPRODUCED", "VALIDATED", "STABLE"}


def _lineage(records):
    """Conservative connected components of shared declared provenance fields."""
    groups = []
    for key, row in sorted(records.items()):
        tokens = {(field, row[field].strip().casefold())
                  for field in ("actor", "source_id", "group", "sha256")}
        matches = [(members, labels) for members, labels in groups if tokens & labels]
        for members, labels in matches:
            groups.remove((members, labels))
        groups.append(({key}.union(*(m for m, _ in matches)),
                       tokens.union(*(t for _, t in matches))))
    return sorted([sorted(members) for members, _ in groups])


def review(model, events, register, bindings, asof, root):
    """Reopen premises lacking a matching, current, scoped validation record.

    root must be a trusted local repository directory. Native TECT checks the
    entire supplied register, including artifact contents; any error aborts.
    Bindings are authored semantic mappings, not proof of claim equivalence.
    """
    from evidence_tect.check import check

    temporal = temporal_snapshot(model, events, asof)
    now = timestamp(asof)
    if not isinstance(register, dict) or register.get("repository") != REPOSITORY:
        raise ValueError("Expected repository-scoped TECT register")
    for name, limit in (("claims", 64), ("evidence", 256), ("reviews", 256)):
        if not isinstance(register.get(name), list) or len(register[name]) > limit:
            raise ValueError("Register collection exceeds bound: " + name)
    # The native checker recursively walks AND dependencies. Require a bounded
    # acyclic graph and cap the number of walk visits, including repeated paths.
    for claim in register["claims"]:
        if (not isinstance(claim, dict) or not isinstance(claim.get("id"), str)
                or not claim["id"].strip() or type(claim.get("version")) is not int
                or claim["version"] < 1):
            raise ValueError("Invalid TECT claim identity or version")
    for row in register["evidence"] + register["reviews"]:
        if not isinstance(row, dict) or type(row.get("claim_version")) is not int or row["claim_version"] < 1:
            raise ValueError("Invalid TECT evidence/review version")
    claims = {c["id"]: c for c in register["claims"]}
    if len(claims) != len(register["claims"]):
        raise ValueError("Duplicate TECT claim")
    visits = 0

    def walk(key, active):
        nonlocal visits
        visits += 1
        if visits > 4096 or key in active or key not in claims:
            raise ValueError("Invalid or over-budget TECT dependencies")
        deps = claims[key].get("dependencies")
        if (not isinstance(deps, list) or len(deps) > 64
                or any(not isinstance(d, str) for d in deps) or len(set(deps)) != len(deps)):
            raise ValueError("Invalid TECT dependencies")
        for dep in deps:
            walk(dep, active | {key})

    for key in claims:
        walk(key, set())
    native = check(register, Path(root), now=now)
    if native.get("result") != "REGISTER_CONSISTENT_NOT_ASSURED":
        raise ValueError("Native TECT consistency check did not pass")
    if not isinstance(bindings, dict) or not bindings.keys() <= model["evidence"].keys():
        raise ValueError("Bindings must reference existing external evidence")
    evidence = {e["id"]: e for e in register["evidence"]}
    # Independently of the native declared-state check, require scoped PASS
    # and no contested/failed evidence on every reachable TECT dependency.
    @lru_cache(maxsize=None)
    def usable_claim(key):
        claim = claims[key]
        rows = [e for e in evidence.values() if e["claim_id"] == key]
        return (claim["state"] in SUPPORTED
                and any(e["kind"] == "validation" and e["result"] == "PASS"
                        and e["scope"] == claim["scope"] for e in rows)
                and not any((e["kind"] == "contradiction" and e["result"] in ("PASS", "UNCERTAIN"))
                            or (e["kind"] != "contradiction" and e["result"] == "FAIL") for e in rows)
                and all(usable_claim(d) for d in claim["dependencies"]))

    active = temporal["snapshot"]["projection"]["snapshot"]["active_external_evidence"]
    filtered = deepcopy(model)
    filtered["evidence"] = {}
    blockers, accepted = {}, {}
    for key, original in model["evidence"].items():
        binding = bindings.get(key)
        if key in bindings:
            if (not isinstance(binding, dict) or set(binding) != {"claim_id", "claim_version", "scope", "evidence_id"}
                    or type(binding["claim_version"]) is not int or binding["claim_version"] < 1
                    or any(not isinstance(binding[k], str) or not binding[k].strip()
                           for k in ("claim_id", "scope", "evidence_id"))):
                raise ValueError("Invalid binding")
        reasons = []
        if key not in active:
            reasons.append("TEMPORALLY_UNAVAILABLE")
        if binding is None:
            reasons.append("MISSING_BINDING")
        else:
            claim = claims.get(binding["claim_id"])
            row = evidence.get(binding["evidence_id"])
            if claim is None or claim["version"] != binding["claim_version"] or claim["scope"] != binding["scope"]:
                reasons.append("CLAIM_SCOPE_OR_VERSION_MISMATCH")
            elif claim["state"] not in SUPPORTED:
                reasons.append("CLAIM_NOT_DECLARED_SUPPORTED")
            elif not usable_claim(binding["claim_id"]):
                reasons.append("TECT_DEPENDENCY_OR_SCOPE_BLOCKED")
            if (row is None or row["claim_id"] != binding["claim_id"]
                    or row["claim_version"] != binding["claim_version"] or row["scope"] != binding["scope"]
                    or row["sha256"] != original["sha256"] or row["source_id"] != original["source"]
                    or row["kind"] != "validation" or row["result"] != "PASS"
                    or timestamp(original["known_at"]) < timestamp(row["observed_at"])
                    or timestamp(original["expires_at"]) > timestamp(row["expires_at"])):
                reasons.append("VALIDATION_RECORD_MISMATCH")
            if any(e["claim_id"] == binding["claim_id"] and e["claim_version"] == binding["claim_version"]
                   and ((e["kind"] == "contradiction" and e["result"] in ("PASS", "UNCERTAIN"))
                        or (e["kind"] in ("validation", "reproduction", "attack") and e["result"] == "FAIL"))
                   for e in evidence.values()):
                reasons.append("CONTESTED_OR_FAILED_EVIDENCE")
        if reasons:
            blockers[key] = reasons
        else:
            accepted[key] = row
            filtered["evidence"][key] = original
    projection = snapshot(filtered, asof)
    data = {"schema": "tga-provenance/1", "temporal": temporal,
            "register_sha256": fingerprint(register), "bindings_sha256": fingerprint(bindings),
            "native_consistency": native, "projection": projection, "blockers": blockers,
            "declared_lineage_groups": _lineage(accepted),
            "source_independence_verified": False, "provenance_authenticated": False,
            "promotion_authorized": False, "execution_authorized": False, "human_review_required": True}
    return {"report": data, "sha256": fingerprint(data)}


def replay(model, events, register, bindings, asof, root, report):
    if not strict_equal(report, review(model, events, register, bindings, asof, root)):
        raise ValueError("Provenance report mismatch")
    return True
