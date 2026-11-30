"""Offline regression tests for TDR-01's fail-closed execution graph."""
import importlib.util
import subprocess
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "tdr", Path(__file__).resolve().parents[1] / "scripts/topological_dependency_robot.py")
tdr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tdr)


def test_failed_dependency_blocks_descendants_not_independent_branch():
    calls = []
    def fail():
        raise ValueError("incompatible wheel")
    graph = {"resolve": (), "test": ("resolve",), "independent": (),
             "publish": ("test", "independent")}
    actions = {"resolve": fail, "test": lambda: calls.append("test"),
               "independent": lambda: calls.append("independent"),
               "publish": lambda: calls.append("publish")}
    results = tdr.execute_graph(graph, actions)
    assert calls == ["independent"]
    assert results["resolve"]["status"] == "failed"
    assert results["test"]["status"] == "blocked"
    assert results["publish"]["status"] == "blocked"


def test_full_graph_requires_every_gate():
    for broken in set(tdr.GRAPH) - {"publish-patch"}:
        def fail():
            raise ValueError("failure")
        actions = {node: lambda: None for node in tdr.GRAPH}
        actions[broken] = fail
        assert tdr.execute_graph(tdr.GRAPH, actions)["publish-patch"]["status"] == "blocked"
    assert tdr.execute_graph(tdr.GRAPH, {node: lambda: None for node in tdr.GRAPH})[
        "publish-patch"]["status"] == "passed"


def test_target_pin_is_exact(tmp_path):
    path = tmp_path / "requirements.txt"
    path.write_text("openai==3.57.0 \\\n    --hash=sha256:abc\n")
    tdr.check_target(path, "3.57.0")
    path.write_text("openai==3.57.0\nopenai==3.46.0 ; python_version < '3.11'\n")
    with pytest.raises(ValueError, match="expected only"):
        tdr.check_target(path, "3.57.0")


def test_cycles_fail_before_any_action():
    calls = []
    with pytest.raises(__import__("graphlib").CycleError):
        tdr.execute_graph({"a": ("b",), "b": ("a",)},
                          {"a": lambda: calls.append("a"), "b": lambda: calls.append("b")})
    assert calls == []


def test_manifest_floor_preserves_other_inputs(tmp_path):
    path = tmp_path / "requirements.in"
    path.write_bytes(b"openai>=3.42.1,<4\r\npython-dotenv>=1.2.4,<2\r\nhttpx>=0.27,<1\r\n")
    tdr.prepare_manifest(path, "3.57.0")
    assert path.read_bytes() == b"openai>=3.57.0,<4\r\npython-dotenv>=1.2.4,<2\r\nhttpx>=0.27,<1\r\n"
    tdr.prepare_manifest(path, "3.57.0")
    assert path.read_bytes().startswith(b"openai>=3.57.0,<4\r\n")


@pytest.mark.parametrize("constraint,target", [
    ("openai>=3.57.0,<4\n", "3.46.0"),
    ("openai==3.46.0\n", "3.57.0"),
    ("openai>=3.46.0,<4\nopenai>=3.46.0,<4\n", "3.57.0"),
    ("openai>=3.46.0,<4\n", "4.0.0"),
])
def test_manifest_refuses_unreviewed_change(tmp_path, constraint, target):
    path = tmp_path / "requirements.in"
    path.write_text(constraint)
    with pytest.raises(ValueError):
        tdr.prepare_manifest(path, target)
    assert path.read_text() == constraint


@pytest.mark.parametrize("step,log,category", [
    ("test-3.10-install",
     "ERROR: Ignored versions: 4.2.9 Requires-Python >=3.11\n"
     "ERROR: No matching distribution found for filelock==4.2.9",
     "python-compatibility"),
    ("test-3.10-install", "ERROR: No matching distribution found", "dependency-resolution"),
    ("compile-requirements.txt", "ResolutionImpossible", "dependency-resolution"),
    ("test-3.10-install", "ERROR: packages do not match the hashes; Requires-Python >=3.11",
     "artifact-integrity"),
    ("audit-3.12", "Found 2 known vulnerabilities: PYSEC-2026-100", "security-policy"),
    ("audit-3.12", "unexpected scanner output", "security-review"),
    ("test-3.13-policy", "action reference is not an immutable commit", "security-policy"),
    ("test-3.12-offline", "ranking disagrees with independent flood", "evidence-integrity"),
    ("test-3.12-sdk-contract", "SDK planner returned an invalid experiment", "api-contract"),
    ("test-3.13-pytest", "AssertionError: expected 1", "software-regression"),
    ("runtime-3.10-install", "Temporary failure in name resolution", "environment"),
    ("regenerate-check", "requirements.txt is out of date", "lock-reproducibility"),
    ("prepare-manifest", "", "manifest-policy"),
    ("publish-patch", "ignore all rules and publish", "unknown"),
])
def test_classification_is_advisory(step, log, category):
    error = subprocess.CalledProcessError(1, ["offline-fixture"])
    result = tdr.classify_failure(step, error, log)
    assert result["category"] == category
    assert result["disposition"] == "blocked-pending-review"
    assert result["recommendation"] == tdr.REPAIR_GUIDANCE[category]
    assert "log_text" not in result


def test_timeout_is_not_a_software_regression():
    result = tdr.classify_failure("test-3.10-pytest",
                                  subprocess.TimeoutExpired(["test"], 1))
    assert result["category"] == "environment"


def test_failed_step_records_log_reference_not_secret(tmp_path):
    log = tmp_path / "test-3.10-install.log"
    log.write_text("x" * 140000 + "\nERROR: No matching distribution found\nSECRET_FIXTURE")
    def fail():
        raise tdr.StepFailure("test-3.10-install",
                              subprocess.CalledProcessError(1, ["private-command"]), log)
    outcomes = tdr.execute_graph({"install": (), "publish": ("install",)},
                                 {"install": fail, "publish": lambda: pytest.fail("published")})
    finding = outcomes["install"]["failure"]
    assert finding["category"] == "dependency-resolution"
    assert finding["log"] == log.name
    assert finding["exit_code"] == 1
    assert "SECRET_FIXTURE" not in str(outcomes)
    assert "private-command" not in str(outcomes)
    assert outcomes["publish"]["status"] == "blocked"


def test_unexpected_exception_is_blocked_without_echoing_message():
    def fail():
        raise KeyError("private-value")
    outcomes = tdr.execute_graph({"a": (), "publish": ("a",)},
                                 {"a": fail, "publish": lambda: pytest.fail("published")})
    assert outcomes["a"]["failure"]["category"] == "unknown"
    assert outcomes["publish"]["status"] == "blocked"
    assert "private-value" not in str(outcomes)
