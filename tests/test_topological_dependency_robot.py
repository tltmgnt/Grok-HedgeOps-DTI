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
