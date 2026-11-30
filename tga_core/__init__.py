"""Cycle 9: offline evidence-aware TGA adapter, never an execution authority."""
from datetime import datetime, timezone
import hashlib
import json
import re

SCHEMA = "tga-core/1"


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def strict_equal(actual, expected):
    """Compare decoded JSON without Boolean/numeric or container aliases."""
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        return (all(type(k) is str for k in actual) and
                all(type(k) is str for k in expected) and
                actual.keys() == expected.keys() and
                all(strict_equal(actual[k], expected[k]) for k in expected))
    if type(expected) is list:
        return len(actual) == len(expected) and all(strict_equal(a, b) for a, b in zip(actual, expected))
    if type(expected) is float:
        try:
            return json.dumps(actual, allow_nan=False) == json.dumps(expected, allow_nan=False)
        except ValueError:
            return False
    return type(expected) in (str, int, bool, type(None)) and actual == expected


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp must be text")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Timezone required")
    return result.astimezone(timezone.utc)


def snapshot(model, asof):
    """Validate a bounded authored AND/OR graph and project time-scoped premises.

    Evidence metadata is caller-supplied, not authenticated. An external premise
    is usable only within its declared time window; it never proves truth.
    """
    now = timestamp(asof)
    if not isinstance(model, dict) or set(model) != {"schema", "goal", "claims", "evidence"} or model["schema"] != SCHEMA:
        raise ValueError("Unsupported model")
    claims, evidence, goal = model["claims"], model["evidence"], model["goal"]
    if not isinstance(claims, dict) or not 1 <= len(claims) <= 64 or not isinstance(evidence, dict):
        raise ValueError("Invalid claim or evidence collection")
    if not isinstance(goal, str) or goal not in claims or not evidence.keys() <= claims.keys():
        raise ValueError("Unknown goal or evidence claim")
    projected, unavailable, active = {}, {}, {}
    edge_count = 0
    for key, node in claims.items():
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}", key):
            raise ValueError("Invalid claim identifier")
        if not isinstance(node, dict) or not {"state", "routes"} <= node.keys() or not node.keys() <= {"state", "routes", "label", "note"}:
            raise ValueError("Invalid claim fields")
        state, routes = node["state"], node["routes"]
        if state not in ("open", "established_external", "derived") or not isinstance(routes, list) or bool(routes) != (state == "derived"):
            raise ValueError("Invalid claim state or routes")
        for route in routes:
            if not isinstance(route, list) or not route or any(not isinstance(x, str) or x not in claims for x in route) or len(set(route)) != len(route):
                raise ValueError("Invalid dependency route")
            edge_count += len(route)
            if edge_count > 256:
                raise ValueError("Dependency budget exceeded")
        if key in evidence and state != "established_external":
            raise ValueError("Evidence may bind only external premises")
        if state == "established_external":
            record = evidence.get(key)
            if key not in evidence:
                unavailable[key] = "MISSING_EVIDENCE"
            else:
                if not isinstance(record, dict) or set(record) != {"sha256", "source", "known_at", "expires_at"}:
                    raise ValueError("Invalid evidence record")
                if not isinstance(record["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", record["sha256"]) or not isinstance(record["source"], str) or not 1 <= len(record["source"].strip()) <= 300:
                    raise ValueError("Invalid evidence reference")
                known, expiry = timestamp(record["known_at"]), timestamp(record["expires_at"])
                if known >= expiry:
                    raise ValueError("Invalid evidence window")
                if now < known:
                    unavailable[key] = "NOT_YET_KNOWN"
                elif now >= expiry:
                    unavailable[key] = "EXPIRED"
                else:
                    active[key] = record.copy()
            if key in unavailable:
                state = "open"
        label, note = node.get("label", key), node.get("note", "")
        if not isinstance(label, str) or not 1 <= len(label.strip()) <= 300 or not isinstance(note, str) or len(note) > 1500:
            raise ValueError("Invalid claim text")
        projected[key] = {"state": state, "routes": [list(r) for r in routes], "label": label, "note": note}
    visiting, done = set(), set()
    def visit(key):
        if key in visiting:
            raise ValueError("Cyclic dependencies")
        if key not in done:
            visiting.add(key)
            for route in projected[key]["routes"]:
                for dep in route:
                    visit(dep)
            visiting.remove(key)
            done.add(key)
    for key in projected:
        visit(key)
    if sum(n["state"] == "open" for n in projected.values()) > 10:
        raise ValueError("Open-leaf budget exceeded")
    # Affected means downstream of stale/missing evidence, not necessarily blocked:
    # alternative routes may remain available. Native analysis resolves that distinction.
    affected = set(unavailable)
    while True:
        added = {k for k, n in projected.items() if any(d in affected for r in n["routes"] for d in r)} - affected
        if not added:
            break
        affected.update(added)
    result = {"schema": SCHEMA, "asof": now.isoformat(), "model_sha256": fingerprint(model),
              "mathos_model": {"schema": 1, "goal": goal, "claims": projected},
              "active_external_evidence": active, "unavailable_evidence": unavailable,
              "affected_claims": sorted(affected), "execution_authorized": False,
              "human_review_required": True, "provenance_authenticated": False}
    return {"snapshot": result, "sha256": fingerprint(result)}


def analyze(model, asof, engine):
    """Reuse the existing pinned MathOS workbench; no replacement solver."""
    from tools.tga_workbench import analyze as native_analyze
    packet = snapshot(model, asof)
    result = {"input": packet, "native": native_analyze(packet["snapshot"]["mathos_model"], engine),
              "execution_authorized": False, "human_review_required": True}
    return {"report": result, "sha256": fingerprint(result)}


def replay(model, asof, submitted, engine):
    from tools.tga_workbench import verify
    expected = analyze(model, asof, engine)
    if not strict_equal(submitted, expected):
        raise ValueError("Report differs from current model or was modified")
    report = expected["report"]
    verify(report["input"]["snapshot"]["mathos_model"], report["native"], engine)
    return True


def from_hedgeops(graph):
    """Author review obligations from validated HOLD reasons, not trading rules."""
    from hedgeops_team.decision_topology.graph import validate_topology
    from hedgeops_team.decision_topology.schema import NodeKind
    validate_topology(graph)
    if graph.source != "deterministic_team":
        raise ValueError("Expected deterministic team graph")
    claims = {"independent_review": {"state": "open", "routes": [], "label": "Independent review"}}
    if graph.disposition == "HOLD":
        for node in graph.nodes:
            if node.kind == NodeKind.REVIEW_REASON:
                key = "blocker_" + fingerprint(node.label)[:24]
                claims[key] = {"state": "open", "routes": [], "label": node.label,
                               "note": "Review this recorded reason; no decision change is implied."}
    claims["review_target"] = {"state": "derived", "routes": [sorted(claims)],
                               "label": "Complete documented review obligations",
                               "note": "Source topology fingerprint: " + fingerprint(graph.to_dict())}
    return {"schema": SCHEMA, "goal": "review_target", "claims": claims, "evidence": {}}
