"""TDR-01: generate a tested OpenAI dependency repair patch from a trusted commit.

Linux only. Run in a disposable, credential-free environment with uv==0.13.5
and CPython 3.10, 3.12, 3.13 installed. Never pushes or changes the source checkout.
"""
import argparse
import ast
from collections import defaultdict, deque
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
    "impact-analysis": ("reproducibility",),
    **{f"runtime-{v}": ("impact-analysis",) for v in VERSIONS},
    **{f"test-{v}": ("impact-analysis",) for v in VERSIONS},
    **{f"audit-{v}": (f"test-{v}",) for v in VERSIONS},
    "publish-patch": tuple(f"{kind}-{v}" for kind in ("runtime", "test", "audit") for v in VERSIONS),
}


# Classification is diagnostic only: no category can override a failed gate.
REPAIR_GUIDANCE = {
    "artifact-integrity": "Quarantine the candidate; verify approved artifact provenance and regenerate hashes using the pinned compiler.",
    "security-policy": "Stop and inspect the security finding or policy violation; never bypass the audit or immutable pins.",
    "security-review": "Determine whether the audit failed operationally or found a vulnerability; require a successful rerun.",
    "python-compatibility": "Inspect Requires-Python and wheel availability; resolve universal locks without removing supported interpreters.",
    "dependency-resolution": "Inspect dependency constraints and available wheels; regenerate runtime then constrained development locks.",
    "lock-reproducibility": "Reconcile manifest and locks with the approved compiler; review the complete generated diff.",
    "evidence-integrity": "Recompute independent evidence and inspect the verification mismatch before accepting any result.",
    "api-contract": "Inspect the provider-specific request and response contract; reproduce with offline mocks before any live test.",
    "software-regression": "Reproduce the failing test in an isolated environment; propose a separately reviewed code fix.",
    "environment": "Repair the isolated runner, toolchain or connectivity; rerun the same gate without weakening policy.",
    "manifest-policy": "Review the requested SDK floor and manifest format; do not force a downgrade or broaden scope.",
    "unknown": "Inspect the original failure and obtain additional evidence before selecting a repair.",
}


class StepFailure(RuntimeError):
    """A failed command with bounded diagnostic evidence and no raw log in its message."""

    def __init__(self, step, error, log_path):
        super().__init__(step)
        self.step = step
        self.error = error
        self.log_path = log_path


def classify_failure(step, error, log=""):
    """Use explicit signals and stage context; never execute instructions from logs."""
    clean = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", log).lower()
    def matches(pattern):
        return re.search(pattern, clean) is not None
    if matches(r"do not match the hashes|hash mismatch|hashes are required|missing artifact hashes|hash verification failed"):
        category, rule = "artifact-integrity", "hash-failure"
    elif matches(r"\b(?:cve-\d{4}-\d+|ghsa-[a-z0-9]+-[a-z0-9]+-[a-z0-9]+|pysec-\d{4}-\d+)\b|found [1-9]\d* known vulnerabilit|action reference is not an immutable commit|inconsistent action commits"):
        category, rule = "security-policy", "security-indicator"
    elif matches(r"journal integrity check failed|disagrees with independent flood|requires independently verified fixture evidence|evidence integrity check failed"):
        category, rule = "evidence-integrity", "verification-mismatch"
    elif isinstance(error, subprocess.TimeoutExpired):
        category, rule = "environment", "command-timeout"
    elif matches(r"temporary failure in name resolution|connection refused|connection reset|network is unreachable|certificate verify failed|read timed out|no space left on device"):
        category, rule = "environment", "runner-or-network"
    elif matches(r"requires-python|requires a different python version|requires python [><=]"):
        category, rule = "python-compatibility", "python-version-indicator"
    elif matches(r"no matching distribution found|could not find a version that satisfies|resolutionimpossible|no solution found|dependencies conflict|conflicting dependencies"):
        category, rule = "dependency-resolution", "resolution-indicator"
    elif matches(r"sdk planner (?:response did not complete|refused|returned an unexpected output item|returned an invalid experiment|must return exactly one text output)|unexpected keyword argument.*(?:background|response_format|max_output_tokens)"):
        category, rule = "api-contract", "provider-contract-indicator"
    elif step.startswith("audit-"):
        category, rule = "security-review", "audit-gate-failed"
    elif step == "prepare-manifest":
        category, rule = "manifest-policy", "manifest-gate-failed"
    elif step in ("reproducibility", "regenerate-check"):
        category, rule = "lock-reproducibility", "regeneration-gate-failed"
    elif step.endswith("-sdk-contract"):
        category, rule = "api-contract", "contract-suite-failed"
    elif step.endswith(("-pytest", "-offline", "-imports")):
        category, rule = "software-regression", "test-or-import-gate-failed"
    elif step.endswith("-policy"):
        category, rule = "security-review", "policy-gate-failed"
    elif isinstance(error, OSError):
        category, rule = "environment", "os-error"
    else:
        category, rule = "unknown", "insufficient-evidence"
    return {"category": category, "rule": rule, "step": step,
            "error_type": type(error).__name__, "recommendation": REPAIR_GUIDANCE[category],
            "disposition": "blocked-pending-review"}


def describe_failure(step, exc):
    if isinstance(exc, StepFailure):
        # Read at most 128 KiB from the end of the local log; never echo log data.
        try:
            with exc.log_path.open("rb") as stream:
                stream.seek(0, os.SEEK_END)
                stream.seek(max(0, stream.tell() - 131072))
                tail = stream.read(131072).decode("utf-8", errors="replace")
        except OSError:
            tail = ""
        result = classify_failure(exc.step, exc.error, tail)
        result["log"] = exc.log_path.name
        if isinstance(exc.error, subprocess.CalledProcessError):
            result["exit_code"] = exc.error.returncode
        return result
    return classify_failure(step, exc)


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
        except Exception as exc:
            results[node] = {"status": "failed", "failure": describe_failure(node, exc)}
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


def canonical_package(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def lock_snapshot(text):
    """Read reviewed uv lock blocks; preserve markers and artifact hash sets."""
    pins = defaultdict(dict)
    current = None
    for raw in text.splitlines():
        line = raw.strip().removesuffix("\\").strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("--hash="):
            if current is None or not re.fullmatch(r"--hash=sha256:[0-9a-fA-F]{64}", line):
                raise ValueError("unexpected artifact hash in lock")
            name, spec = current
            pins[name][spec].add(line.lower())
            continue
        match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9_.-]*)(\[[^\]]+\])?==([^\s;]+)(\s*;.+)?", line)
        if raw[:1].isspace() or not match:
            raise ValueError("unsupported lock syntax; manual review required")
        name = canonical_package(match[1])
        spec = (match[2] or "", match[3], (match[4] or "").strip())
        if spec in pins[name]:
            raise ValueError("duplicate lock pin")
        pins[name][spec] = set()
        current = name, spec
    if not pins or any(not hashes for specs in pins.values() for hashes in specs.values()):
        raise ValueError("lock has missing artifact hashes")
    return {name: {spec: tuple(sorted(hashes)) for spec, hashes in specs.items()}
            for name, specs in pins.items()}


def lock_changes(before, after):
    old, new = lock_snapshot(before), lock_snapshot(after)
    result = {}
    for name in sorted(old.keys() | new.keys()):
        if name not in old:
            result[name] = "added"
        elif name not in new:
            result[name] = "removed"
        elif old[name].keys() != new[name].keys():
            result[name] = "pin-marker-or-extra-changed"
        elif old[name] != new[name]:
            result[name] = "artifact-hashes-changed"
    return result


# Distribution names are not guaranteed to equal import names. These aliases
# are explicit hints, not authoritative metadata or proof of dependency closure.
IMPORT_ALIASES = {
    "python-dotenv": ("dotenv",),
    "pyyaml": ("yaml",),
    "pip-audit": ("pip_audit",),
    "typing-extensions": ("typing_extensions",),
    "pydantic-core": ("pydantic_core",),
    "beautifulsoup4": ("bs4",),
    "pillow": ("PIL",),
    "scikit-learn": ("sklearn",),
}


def module_aliases(path):
    parts = path.removesuffix(".py").split("/")
    if parts[-1] == "__init__":
        parts.pop()
    return {".".join(parts[i:]) for i in range(len(parts)) if
            all(part.isidentifier() for part in parts[i:])}


def static_imports(path, source):
    """Return conservative import names, including imports in lazy branches."""
    imports, dynamic = set(), False
    tree = ast.parse(source, filename=path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                package = path.split("/")[:-1]
                trim = node.level - 1
                if trim > len(package):
                    dynamic = True
                    continue
                base = package[:len(package) - trim]
                module = ".".join(base + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            if module:
                imports.add(module)
            imports.update(".".join(filter(None, (module, alias.name)))
                           for alias in node.names if alias.name != "*")
            if any(alias.name == "*" for alias in node.names):
                dynamic = True
        elif isinstance(node, ast.Call):
            func = node.func
            if (isinstance(func, ast.Name) and func.id in ("__import__", "import_module", "exec", "eval")
                    or isinstance(func, ast.Attribute) and func.attr in ("import_module", "exec_module")):
                dynamic = True
    return imports, dynamic


def analyze_impact(before_locks, after_locks, sources):
    """Reverse-reachability hints, never an authorization to skip any gate."""
    changes = {name: lock_changes(before_locks[name], after_locks[name])
               for name in sorted(before_locks)}
    packages = set().union(*(set(change) for change in changes.values()))
    aliases = defaultdict(set)
    for path in sources:
        for alias in module_aliases(path):
            aliases[alias].add(path)
    roots = defaultdict(set)
    for package in packages:
        for name in IMPORT_ALIASES.get(package, (package.replace("-", "_"),)):
            roots[name].add(package)
    direct, reverse = defaultdict(set), defaultdict(set)
    incomplete = []
    for path, source in sorted(sources.items()):
        try:
            imports, dynamic = static_imports(path, source)
        except (SyntaxError, ValueError, UnicodeError, RecursionError):
            incomplete.append({"path": path, "reason": "unparsed-source"})
            continue
        if dynamic:
            incomplete.append({"path": path, "reason": "dynamic-or-wildcard-import"})
        for name in imports:
            parts = name.split(".")
            for package in roots.get(parts[0], ()):
                direct[path].add(package)
            for i in range(1, len(parts) + 1):
                for provider in aliases.get(".".join(parts[:i]), ()):
                    if provider != path:
                        reverse[provider].add(path)
    affected = set(direct)
    queue = deque(sorted(affected))
    while queue:
        for consumer in sorted(reverse.get(queue.popleft(), ())):
            if consumer not in affected:
                affected.add(consumer)
                queue.append(consumer)
    matched = set().union(*direct.values()) if direct else set()
    return {
        "schema_version": 1,
        "mode": "advisory-full-validation-required",
        "lock_changes": changes,
        "direct_importers": {path: sorted(names) for path, names in sorted(direct.items())},
        "downstream_importers": sorted(affected - set(direct)),
        "affected_test_files": sorted(path for path in affected if
                                      path.startswith("tests/") or path.rsplit("/", 1)[-1].startswith("test_")),
        "packages_without_static_match": sorted(packages - matched),
        "incomplete_source_analysis": incomplete,
        "mandatory_gates": sorted(GRAPH["publish-patch"]),
        "limitations": ["Import names are heuristic; dynamic and native dependencies may be missed.",
                        "Local module aliases may overestimate impact; transitive distribution metadata is not resolved.",
                        "No test or security gate can be skipped using this report."],
    }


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
                log_path = output / f"{label}.log"
                try:
                    with log_path.open("w") as log:
                        subprocess.run(command, cwd=cwd, env=env, stdout=log,
                                       stderr=subprocess.STDOUT, check=True, timeout=1800)
                except (OSError, subprocess.SubprocessError) as exc:
                    raise StepFailure(label, exc, log_path) from exc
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
                before_locks = {name: (checkout / name).read_text() for name in LOCKS}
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
                def impact():
                    tracked = subprocess.check_output([git, "ls-files", "-z"], cwd=checkout,
                                                      env=env, timeout=60).decode("utf-8").split("\0")
                    sources = {}
                    omitted = []
                    for name in sorted(set(tracked)):
                        if not name.endswith(".py"):
                            continue
                        path = checkout / name
                        if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
                            omitted.append({"path": name, "reason": "unsupported-or-oversized-source"})
                            continue
                        try:
                            sources[name] = path.read_text(encoding="utf-8")
                        except UnicodeError:
                            omitted.append({"path": name, "reason": "non-utf8-source"})
                    candidate = {name: (checkout / name).read_text() for name in LOCKS}
                    result = analyze_impact(before_locks, candidate, sources)
                    result["incomplete_source_analysis"].extend(omitted)
                    report["impact_analysis"] = result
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
                    run(f"{label}-sdk-contract", [py, "-m", "unittest", "discover", "-s",
                        "curriculum/terrain_market_resilience", "-p", "test_sensitivity_agent.py"])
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
                    "impact-analysis": impact,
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
    except Exception as exc:
        report["status"] = "failed"
        report["failure"] = describe_failure("orchestration", exc)
        report.pop("patch_sha256", None)
        report.pop("candidate_hashes", None)
        (output / "repair.patch").unlink(missing_ok=True)
    finally:
        report["failure_classification_version"] = 1
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        (output / "evidence.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["status"], output)
    return 0 if report["status"] == "candidate-ready-for-review" else 1


if __name__ == "__main__":
    raise SystemExit(main())
