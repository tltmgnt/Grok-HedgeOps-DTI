"""TDR-01: generate a tested OpenAI dependency repair patch from a trusted commit.

Linux only. Run in a disposable, credential-free environment with uv==0.13.5
and CPython 3.10, 3.12, 3.13 installed. Never pushes or changes the source checkout.
"""
import argparse
from datetime import datetime, timezone
from graphlib import TopologicalSorter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCKS = ("requirements.txt", "requirements-dev.txt")
REPAIR_FILES = ("requirements.in", *LOCKS)
VERSIONS = ("3.10", "3.12", "3.13")
UV_VERSION = "0.13.5"
GRAPH = {
    "prepare-manifest": (),
    "resolve-runtime": ("prepare-manifest",),
    "resolve-dev": ("resolve-runtime",),
    "reproducibility": ("resolve-dev",),
    **{f"runtime-{v}": ("reproducibility",) for v in VERSIONS},
    **{f"test-{v}": ("reproducibility",) for v in VERSIONS},
    **{f"audit-{v}": (f"test-{v}",) for v in VERSIONS},
    "publish-patch": tuple(f"{kind}-{v}" for kind in ("runtime", "test", "audit") for v in VERSIONS),
}


def execute_graph(graph, actions):
    """Record independently verifiable outcomes; never run a blocked descendant."""
    results = {}
    for node in TopologicalSorter(graph).static_order():
        blocked = [p for p in graph[node] if results[p]["status"] != "passed"]
        if blocked:
            results[node] = {"status": "blocked", "prerequisites": blocked}
            continue
        try:
            actions[node]()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            results[node] = {"status": "failed", "error": str(exc)}
        else:
            results[node] = {"status": "passed"}
    return results


def check_target(path, target):
    pins = re.findall(r"(?m)^openai==([^\s;\\]+)", path.read_text())
    if not pins or set(pins) != {target}:
        raise ValueError(f"{path.name}: expected only OpenAI {target}; got {pins}")


def prepare_manifest(path, target):
    """Raise the SDK floor without changing unrelated inputs or allowing downgrades."""
    if not re.fullmatch(r"3\.\d+\.\d+", target):
        raise ValueError("target must be an exact stable OpenAI 3.x version")
    original = path.read_bytes().decode("utf-8")
    pattern = r"(?m)^openai>=(3\.\d+\.\d+),<4(?=\r?$)"
    matches = list(re.finditer(pattern, original))
    if len(matches) != 1:
        raise ValueError("unexpected OpenAI manifest constraint; manual review required")
    if tuple(map(int, target.split("."))) < tuple(map(int, matches[0][1].split("."))):
        raise ValueError("refusing to lower the OpenAI manifest floor")
    path.write_bytes(re.sub(pattern, f"openai>={target},<4", original).encode("utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default="3.57.0")
    parser.add_argument("--output", type=Path, required=True,
                        help="New directory outside the repository for evidence and patch")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"3\.\d+\.\d+", args.target):
        parser.error("target must be an exact stable OpenAI 3.x version")
    output = args.output.resolve()
    if output == ROOT or ROOT in output.parents:
        parser.error("output must be outside the repository")
    if os.name != "posix" or not __import__("sys").platform.startswith("linux"):
        parser.error("use a disposable Linux environment matching the CI platform")
    uv = shutil.which("uv")
    git = shutil.which("git")
    interpreters = {v: shutil.which(f"python{v}") for v in VERSIONS}
    if not uv or not git or not all(interpreters.values()):
        parser.error("install git, uv and all three supported Python interpreters")
    output.mkdir(parents=True, exist_ok=False)
    report = {"target": args.target, "graph": GRAPH,
              "started_at": datetime.now(timezone.utc).isoformat(),
              "results": {}, "status": "failed"}
    try:
        with tempfile.TemporaryDirectory(prefix="tdr-") as temp:
            workspace = Path(temp)
            checkout = workspace / "source"
            home = workspace / "home"
            home.mkdir()
            # Deliberately do not inherit API keys, broker keys, pip config or tokens.
            env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": str(home),
                   "LANG": "C.UTF-8", "CI": "true", "PIP_CONFIG_FILE": os.devnull,
                   "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                   "UV_NO_CONFIG": "1", "GIT_CONFIG_NOSYSTEM": "1"}
            def run(label, command, cwd=checkout):
                with (output / f"{label}.log").open("w") as log:
                    subprocess.run(command, cwd=cwd, env=env, stdout=log,
                                   stderr=subprocess.STDOUT, check=True, timeout=1800)
            def capture(command, cwd=checkout):
                return subprocess.check_output(command, cwd=cwd, env=env,
                                               timeout=60, text=True).strip()
            if capture([uv, "--version"], ROOT).split()[1] != UV_VERSION:
                raise ValueError(f"expected uv=={UV_VERSION}")
            report["base_sha"] = capture([git, "rev-parse", "HEAD"], ROOT)
            run("checkout", [git, "-c", "core.hooksPath=/dev/null", "worktree",
                             "add", "--detach", str(checkout), report["base_sha"]], ROOT)
            try:
                report["original_hashes"] = {name: digest(checkout / name) for name in REPAIR_FILES}
                def resolve(source, destination, constraint=None):
                    command = [uv, "pip", "compile", "--universal", "--python-version", "3.10",
                               "--python", interpreters["3.10"], "--generate-hashes",
                               "--custom-compile-command", "python scripts/lock_dependencies.py",
                               "--upgrade-package", f"openai=={args.target}",
                               source, "-o", destination]
                    if constraint:
                        command.extend(["--constraint", constraint])
                    run(f"compile-{destination}", command)
                    check_target(checkout / destination, args.target)
                def reproducibility():
                    run("regenerate-check", [interpreters["3.10"],
                                             "scripts/lock_dependencies.py", "--check"])
                def install(label, version, lock):
                    base = interpreters[version]
                    actual = capture([base, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"])
                    if actual != version:
                        raise ValueError(f"expected Python {version}, got {actual}")
                    directory = workspace / label
                    run(f"{label}-venv", [base, "-m", "venv", str(directory)])
                    py = str(directory / "bin/python")
                    run(f"{label}-install", [py, "-m", "pip", "install",
                                             "--require-hashes", "--only-binary=:all:", "-r", lock])
                    run(f"{label}-pip-check", [py, "-m", "pip", "check"])
                    actual_sdk = capture([py, "-c",
                                          "from importlib.metadata import version; print(version('openai'))"])
                    if actual_sdk != args.target:
                        raise ValueError(f"expected OpenAI {args.target}, got {actual_sdk}")
                    return py
                test_envs = {}
                def test(version):
                    label = f"test-{version}"
                    py = install(label, version, LOCKS[1])
                    run(f"{label}-policy", [py, "scripts/check_dependency_policy.py"])
                    run(f"{label}-pytest", [py, "-m", "pytest", "tests/", "-q"])
                    run(f"{label}-offline", [py, "release_check.py", "--verbose"])
                    test_envs[version] = py
                def runtime(version):
                    label = f"runtime-{version}"
                    py = install(label, version, LOCKS[0])
                    run(f"{label}-imports", [py, "-c", "import agent, paper_research_agent"])
                def audit(version):
                    run(f"audit-{version}", [test_envs[version], "-m", "pip_audit"])
                def publish():
                    changed = capture([git, "diff", "--name-only"]).splitlines()
                    if not changed or not set(changed).issubset(REPAIR_FILES):
                        raise ValueError(f"expected dependency-only changes, got {changed}")
                    patch = subprocess.check_output([git, "diff", "--binary", "--", *REPAIR_FILES],
                                                    cwd=checkout, env=env, timeout=60)
                    report["candidate_hashes"] = {name: digest(checkout / name) for name in REPAIR_FILES}
                    report["patch_sha256"] = hashlib.sha256(patch).hexdigest()
                    (output / "repair.patch").write_bytes(patch)
                actions = {
                    "prepare-manifest": lambda: prepare_manifest(checkout / "requirements.in", args.target),
                    "resolve-runtime": lambda: resolve("requirements.in", LOCKS[0]),
                    "resolve-dev": lambda: resolve("requirements-dev.in", LOCKS[1], LOCKS[0]),
                    "reproducibility": reproducibility,
                    **{f"runtime-{v}": lambda v=v: runtime(v) for v in VERSIONS},
                    **{f"test-{v}": lambda v=v: test(v) for v in VERSIONS},
                    **{f"audit-{v}": lambda v=v: audit(v) for v in VERSIONS},
                    "publish-patch": publish,
                }
                report["results"] = execute_graph(GRAPH, actions)
                if report["results"]["publish-patch"]["status"] == "passed":
                    report["status"] = "candidate-ready-for-review"
            finally:
                run("cleanup", [git, "worktree", "remove", "--force", str(checkout)], ROOT)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        report["status"] = "failed"
        report["error"] = str(exc)
        report.pop("patch_sha256", None)
        report.pop("candidate_hashes", None)
        (output / "repair.patch").unlink(missing_ok=True)
    finally:
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        (output / "evidence.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["status"], output)
    return 0 if report["status"] == "candidate-ready-for-review" else 1


if __name__ == "__main__":
    raise SystemExit(main())
