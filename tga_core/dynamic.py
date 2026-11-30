"""Offline, model-relative temporal review; never changes evidence or authority."""
from . import strict_equal
from copy import deepcopy

from . import fingerprint, snapshot, timestamp


def temporal_snapshot(model, events, asof):
    """Apply explicit, digest-bound negative evidence events known by asof.

    Events are caller assertions, not authenticated findings. No reinstatement:
    use a separately reviewed model revision to replace evidence.
    """
    baseline = snapshot(model, asof)
    now = timestamp(asof)
    if not isinstance(events, list) or len(events) > 256:
        raise ValueError("Expected at most 256 evidence events")
    normalized = []
    seen = set()
    for event in events:
        if not isinstance(event, dict) or set(event) != {"claim", "evidence_sha256", "known_at", "kind"}:
            raise ValueError("Invalid event fields")
        key = event["claim"]
        if not isinstance(key, str) or key not in model["evidence"]:
            raise ValueError("Event must reference existing external evidence")
        evidence = model["evidence"][key]
        if event["evidence_sha256"] != evidence["sha256"] or event["kind"] not in ("REVOKED", "CONTRADICTED"):
            raise ValueError("Invalid event digest or kind")
        known = timestamp(event["known_at"])
        if known < timestamp(evidence["known_at"]):
            raise ValueError("Event predates referenced evidence")
        row = dict(event, known_at=known.isoformat())
        identity = fingerprint(row)
        if identity in seen:
            raise ValueError("Duplicate event")
        seen.add(identity)
        normalized.append(row)
    applied = sorted((e for e in normalized if timestamp(e["known_at"]) <= now),
                     key=lambda e: (e["known_at"], e["claim"], e["kind"]))
    filtered = deepcopy(model)
    for event in applied:
        filtered["evidence"].pop(event["claim"], None)
    projection = snapshot(filtered, asof)
    data = {"schema": "tga-temporal/1", "baseline": baseline, "projection": projection,
            "applied_events": applied, "execution_authorized": False,
            "human_review_required": True, "provenance_authenticated": False}
    return {"snapshot": data, "sha256": fingerprint(data)}


def _states(claims, previous=None, changed=()):
    """Evaluate current premise availability, reusing only unaffected values."""
    values = {} if previous is None else dict(previous)
    dirty = set(claims) if previous is None else set(changed)
    reverse = {key: set() for key in claims}
    for key, node in claims.items():
        for route in node["routes"]:
            for dep in route:
                reverse[dep].add(key)
    pending = list(dirty)
    while pending:
        for parent in reverse[pending.pop()] - dirty:
            dirty.add(parent)
            pending.append(parent)
    evaluated = set()

    def visit(key):
        if key not in dirty or key in evaluated:
            return values[key]
        node = claims[key]
        # Visit all dependencies even when an OR alternative is already true.
        routes = [[visit(dep) for dep in route] for route in node["routes"]]
        values[key] = node["state"] == "established_external" or any(all(route) for route in routes)
        evaluated.add(key)
        return values[key]

    for key in sorted(claims):
        visit(key)
    return values, sorted(evaluated)


def compare(model, events, before, after):
    """Compare two times on one fixed graph; open means not currently supported."""
    if timestamp(before) >= timestamp(after):
        raise ValueError("Expected strictly increasing times")
    first, last = (temporal_snapshot(model, events, t) for t in (before, after))
    a, b = (p["snapshot"]["projection"]["snapshot"]["mathos_model"]["claims"] for p in (first, last))
    old, _ = _states(a)
    changed = sorted(k for k in a if a[k]["state"] != b[k]["state"])
    new, evaluated = _states(b, old, changed)
    full, _ = _states(b)
    if new != full:
        raise ValueError("Incremental evaluation disagrees with full evaluation")
    data = {"schema": "tga-temporal-delta/1", "before": first, "after": last,
            "changed_premises": changed, "reevaluated_claims": evaluated,
            "newly_unsupported": sorted(k for k in old if old[k] and not new[k]),
            "newly_supported": sorted(k for k in old if not old[k] and new[k]),
            "goal_supported_before": old[model["goal"]], "goal_supported_after": new[model["goal"]],
            "full_recalculation_match": True, "execution_authorized": False,
            "human_review_required": True}
    return {"report": data, "sha256": fingerprint(data)}


def analyze_at(model, events, asof, engine):
    """Delegate exact gap sets to the existing native workbench."""
    from tools.tga_workbench import analyze
    packet = temporal_snapshot(model, events, asof)
    projected = packet["snapshot"]["projection"]["snapshot"]["mathos_model"]
    data = {"input": packet, "native": analyze(projected, engine),
            "execution_authorized": False, "human_review_required": True}
    return {"report": data, "sha256": fingerprint(data)}


def replay(model, events, before, after, report):
    """Bind the delta to the supplied model, event history and exact times."""
    if not strict_equal(report, compare(model, events, before, after)):
        raise ValueError("Temporal report mismatch")
    return True
