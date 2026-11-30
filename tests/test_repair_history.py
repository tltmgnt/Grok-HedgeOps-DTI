"""Offline tests for TDR-06: history must never authorize a candidate."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "repair_history", Path(__file__).resolve().parents[1] / "scripts/repair_history.py")
history = importlib.util.module_from_spec(spec)
spec.loader.exec_module(history)


def report(success=False):
    result = {"target": "3.57.0", "base_sha": "a" * 40,
              "status": "candidate-ready-for-review" if success else "failed",
              "original_hashes": {name: "b" * 64 for name in history.FILES},
              "results": {"resolve-runtime": {"status": "failed", "failure": {
                  "category": "python-compatibility", "raw": "SECRET_FIXTURE"}}}}
    patch = b"synthetic patch fixture"
    if success:
        result["results"] = {gate: {"status": "passed"} for gate in history.GATES}
        result["candidate_hashes"] = {name: "c" * 64 for name in history.FILES}
        result["patch_sha256"] = history.sha(patch)
    return json.dumps(result).encode(), patch if success else None


@pytest.fixture
def ledger(tmp_path):
    instance = history.Ledger(tmp_path / "ledger.sqlite")
    try:
        yield instance
    finally:
        instance.close()


def test_failure_history_is_allowlisted_and_advisory(ledger):
    raw, _ = report()
    head = ledger.record(raw, expected_head=history.ZERO)
    result = ledger.lookup(target="3.57.0", base="a" * 40, expected_head=head)
    assert result["fresh_validation_required"] is True
    assert result["records"][0]["categories"] == ["python-compatibility"]
    assert "SECRET_FIXTURE" not in str(result)
    assert ledger.lookup(target="3.58.0")["records"] == []


def test_candidate_requires_patch_and_all_gates(ledger):
    raw, patch = report(True)
    for invalid in (None, b"altered"):
        with pytest.raises(ValueError):
            ledger.record(raw, invalid)
    partial = json.loads(raw)
    partial["results"].pop("audit-3.10")
    with pytest.raises(ValueError):
        ledger.record(json.dumps(partial).encode(), patch)
    assert ledger.verify()[0] == history.ZERO
    ledger.record(raw, patch)
    assert ledger.lookup()["records"][0]["reported_status"] == "candidate-ready-for-review"
    assert ledger.lookup()["fresh_validation_required"] is True


def test_revocation_preserves_original_and_prevents_duplicate(ledger):
    raw, patch = report(True)
    first = ledger.record(raw, patch)
    report_id = history.sha(raw)
    second = ledger.revoke(report_id, "new-security-finding", first)
    result = ledger.lookup(expected_head=second)
    assert result["records"][0]["revoked"]
    assert result["records"][0]["revocation_reason"] == "new-security-finding"
    assert len(ledger.verify()[1]) == 2
    for operation in (lambda: ledger.record(raw, patch),
                      lambda: ledger.revoke(report_id, "manual-review")):
        with pytest.raises(ValueError):
            operation()
    assert ledger.verify()[0] == second


def test_mutation_and_truncation_detected(ledger):
    raw, _ = report()
    first = ledger.record(raw)
    ledger.db.execute("UPDATE events SET body = ? WHERE seq = 0", ("{}",))
    with pytest.raises(ValueError):
        ledger.verify()
    ledger.db.execute("DELETE FROM events")
    with pytest.raises(ValueError, match="externally retained"):
        ledger.verify(first)


def test_stale_head_prevents_append_and_failed_candidate_is_rejected(ledger):
    raw, _ = report()
    head = ledger.record(raw)
    with pytest.raises(ValueError):
        ledger.revoke(history.sha(raw), "manual-review", history.ZERO)
    assert ledger.verify()[0] == head
    bad = json.loads(raw)
    bad["patch_sha256"] = "c" * 64
    with pytest.raises(ValueError):
        ledger.record(json.dumps(bad).encode())


def test_graph_contract_stays_aligned():
    robot_spec = importlib.util.spec_from_file_location(
        "robot", Path(__file__).resolve().parents[1] / "scripts/topological_dependency_robot.py")
    robot = importlib.util.module_from_spec(robot_spec)
    robot_spec.loader.exec_module(robot)
    assert history.GATES == set(robot.GRAPH)
    assert history.CATEGORIES == set(robot.REPAIR_GUIDANCE)
    assert history.FILES == set(robot.REPAIR_FILES)
