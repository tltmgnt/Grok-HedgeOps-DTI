"""Offline regression tests for TDR-01's fail-closed execution graph."""
import importlib.util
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
    for broken in ("resolve-runtime", "resolve-dev", "reproducibility",
                   "runtime-smoke", "test-3.10", "test-3.12", "test-3.13", "audit"):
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
