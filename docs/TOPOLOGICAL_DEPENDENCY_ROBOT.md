# TDR-01: topological dependency repair robot

## Incident: Dependabot PR #99

PR #99 proposes OpenAI 3.46.0 → 3.57.0. The Python 3.10 job
(139171313248, run 45604385842) fails installing filelock==4.2.9,
which requires Python >=3.11. The PR removes universal conditional
markers for filelock and other packages. The Python 3.12/3.13 jobs,
runtime-lock and dependency-audit passed in that historical run.
This is not proof that a new candidate is safe.

## Run

Use a disposable Linux runner, without repository write tokens, API keys,
broker keys, or personal files. Install the repository's approved uv
0.13.5 in a separate environment, and make python3.10, python3.12,
python3.13 available on PATH. Review the trusted committed source first.

```sh
python -m pip install 'uv==0.13.5'
python scripts/topological_dependency_robot.py --target 3.57.0 --output /tmp/tdr-01-review
```

The robot creates a detached worktree at HEAD, raises the OpenAI lower bound
in requirements.in (refusing downgrades and unexpected constraint syntax), then resolves runtime and
development dependencies under the runtime lock, checks exact target pins,
regenerates the locks for reproducibility, installs hash-verified wheels in
fresh production and development virtual environments for each of Python 3.10,
3.12 and 3.13, runs runtime imports, dependency policy, pytest, offline release
checks and pip-audit for each version, and publishes a dependency-only repair.patch
(requirements.in and the two generated locks)
only if every required gate passes. Each step has a log and evidence.json
records the base commit, manifest and lock digests, DAG outcomes and candidate
patch digest. If final cleanup fails, patch evidence is revoked and the patch removed.
Failure blocks dependent steps and never produces an accepted patch.
The worktree is removed; no push, merge, trading operation or live API test
is performed. Run only in an isolated environment; environment-variable
filtering is not a security sandbox or network restriction.

After reviewing evidence, apply the patch against its recorded base on a
separate review branch using git apply --check followed by git apply.
Review package changes, release notes and security advisories, then rerun
the repository's full CI and require human approval before merge.
Do not manually change artifact hashes or remove supported Python versions.

## SDK feature selection

The release notes attached to PR #99 list Responses background windows
and new model identifiers, Live model/MCP/WebRTC additions, and changes
to Managed Agents budget event types. The project's OpenAI-compatible
xAI Chat Completions clients are not equivalent to the OpenAI Responses
API; no new model, provider, background mode, MCP server or trading
permission is enabled automatically. Existing offline research and
provider-specific contracts are tested. Feature integration requires
a separate scoped change and provider-specific contract tests; support
in an SDK is not evidence of API entitlement or provider compatibility.

## Limitations

Current main stores the Python tests workflow under .github/workflows-paused.
This change does not reactivate paused workflows. The CLI is explicitly
invoked; there is no scheduled or privileged automatic execution.
The patch has not been generated in the connector environment; package
resolution, all runtime checks and full CI must still run. Other platform
compatibility is not certified. Cycle 9 PR #102 and trading code remain
untouched.

## TDR-02: static incident evidence

Compared the reviewed baseline lock blobs with PR #99 head `02d5ec632d0a63849dbc7e6bff10d97510dd57f3`.
Package names below had conditional pins in the baseline but none in the proposal.
This is a structural comparison, not a metadata or vulnerability audit.

- `requirements.txt`: `exceptiongroup`, `httpcore2`, `httpx2`, `httpx2-jsfetch`, `jiter`, `truststore`.
  Baseline blob `1344442228ec8ce7194b12d39ebd6c1f52a9f3b6`; proposed blob `f39aaf162124c02ee90c18ddde9b67a4ebfe10dc`.
- `requirements-dev.txt`: `colorama`, `exceptiongroup`, `filelock`, `httpcore2`, `httpx2`, `httpx2-jsfetch`, `jiter`, `platformdirs`, `stevedore`, `truststore`.
  Baseline blob `b07629b82345f9ce64851f5801c24ebf8653e91c`; proposed blob `7449607ab5a1376af9f6e2913cd2a1350b8448d5`.

The repaired candidate must be generated with the approved compiler and tested;
these findings do not justify manually transplanting package hashes.


## TDR-04: regression classification and repair routing

Each failed command carries a step name, exception type, exit code when
available, and a local log reference. The classifier reads at most the
last 128 KiB of a failed command's log, removes terminal color escapes
and applies deterministic rules. It records a category, matching rule,
and fixed repair recommendation in evidence.json (classification version
1). Raw log text and exception messages are not copied into the report.
Raw local logs may still contain sensitive material and must be reviewed
before sharing.

| Category | Review procedure |
|---|---|
| artifact-integrity | Quarantine; verify provenance and regenerate approved hashes. |
| security-policy | Inspect the vulnerability indicator or policy violation; do not suppress the gate. |
| security-review | Determine whether audit/policy failure was operational or substantive. |
| python-compatibility | Review Python metadata, markers and compatible wheels. |
| dependency-resolution | Reconcile constraints with universal resolution. |
| lock-reproducibility | Regenerate and review both locks. |
| evidence-integrity | Recompute independent evidence; inspect mismatch. |
| api-contract | Reproduce provider contract failure using offline mocks. |
| software-regression | Isolate test/import failure; separately review code fix. |
| environment | Repair runner/toolchain/connectivity and rerun the same gate. |
| manifest-policy | Review SDK floor and input syntax without downgrading. |
| unknown | Require additional evidence and human review. |

These are diagnostic hints, not proofs of root cause. A log can contain
multiple signals; the first matching rule wins, with artifact and
security indicators taking priority. Earlier log content may be outside
the bounded tail. All categories retain blocked-pending-review;
no classifier output authorizes publication, automatic retries, security
exceptions, arbitrary commands, or changes to trading operations.

The historical PR #99 error contained both Requires-Python >=3.11 and
No matching distribution found for filelock==4.2.9. The corresponding
regression fixture expects python-compatibility. A generic missing wheel
without a Python-version indicator is only dependency-resolution.

Each of the three Python test gates now also runs the synthetic research
SDK contract suite explicitly using unittest discovery, after the root
pytest suite and offline release check. The contract suite mocks SDK and
transport objects; it does not establish actual SDK API compatibility.
The full candidate repair and real installation matrix remain unexecuted.


## TDR-05: incremental impact analysis

After universal lock regeneration and reproducibility checks, the robot
compares baseline and candidate runtime/development locks. It recognizes
added or removed distributions, changed exact versions, extras and
conditional markers, and hash-only changes. Artifact hash order and
provenance comments are not treated as changes. Unsupported or unhashed
lock syntax stops this gate for manual review; the parser is intended
for the repository's uv-generated lock format, not arbitrary pip inputs.

The robot scans tracked Python source files without importing or executing
them, using AST import statements (including imports inside functions).
It builds conservative local-module aliases and walks the reverse import
graph from direct consumers of changed packages to downstream consumers,
terminating even when imports form cycles. It reports potentially affected
test files, changed packages without a static match, and unparsed, omitted
or dynamic/wildcard-import files in evidence.json under impact_analysis.

This is a heuristic static source-impact report, not a complete package
dependency resolver or proof of behavior. Distribution-to-import mappings
are partly heuristic; same-named modules can produce false positives and
native extensions, plugins, transitive distribution metadata, dynamic
imports and external APIs can be missed. No detected impact does not imply
no regression. The full nine runtime, test and audit gates still run on
every candidate; the report cannot waive them or modify trading code.
The impact analysis itself is now a prerequisite for the matrix.

The added regression fixtures exercise Python marker loss, hash-only
changes, package additions/removals, aliases, cyclic and relative imports,
unparseable source, and the no-change case. The actual repair candidate
and full matrix have not been executed in the connector environment.


## TDR-06: evidence-aware repair history

The optional local history tool stores summarized completed robot reports
in a SQLite database outside the repository. It uses a transactional
SHA-256 hash chain. No credentials, raw logs, arbitrary repair commands,
model outputs or trading records are copied into the ledger. It stores
the report digest, base commit, requested SDK version, recorded gate
states, known failure categories, and available dependency/patch digests.

After running TDR in a disposable environment, explicitly record its
evidence in a trusted local directory. A candidate-ready report requires
the corresponding patch bytes and all current validation gates marked
passed; a failed run must not carry an unrevoked candidate patch.
Failures before a base commit is established cannot be recorded.

```sh
# Record a failed run (no candidate patch).
python scripts/repair_history.py --ledger /path/to/private/repair.sqlite record /tmp/tdr-01-review/evidence.json
# Alternatively, record a candidate-ready report and its matching patch.
python scripts/repair_history.py --ledger /path/to/private/repair.sqlite record /tmp/tdr-01-review/evidence.json --patch /tmp/tdr-01-review/repair.patch
# Review previous incidents for an SDK target.
python scripts/repair_history.py --ledger /path/to/private/repair.sqlite lookup --target 3.57.0
# Verify against a chain head retained independently of the database.
python scripts/repair_history.py --ledger /path/to/private/repair.sqlite --expected-head HEAD_SHA256 verify
# Revoke a report without erasing its historical record.
python scripts/repair_history.py --ledger /path/to/private/repair.sqlite --expected-head HEAD_SHA256 revoke REPORT_SHA256 --reason new-security-finding
```

HEAD_SHA256 and REPORT_SHA256 are placeholders. Retain the returned head
in a separate trusted record after each append. Use a private directory
with restricted permissions; the database is not encrypted by this tool.
The hash chain detects inconsistent edits but cannot by itself prove
authorship, truthful test execution, or resist an attacker who can
rewrite the whole database and its external checkpoint. The patch digest
check establishes byte consistency, not patch safety. The ledger records
claims from local reports; it does not independently replay them.

Revocations are appended, never used to erase the original record. A
revoked report stays visible with its reason; duplicate byte-identical
reports and repeated revocations are rejected. All lookups are advisory
and require fresh validation. No stored outcome is read by the robot
as a gate waiver, automatic retry, merge authorization or executable
repair. The operator explicitly consults history before a new run.
This design is independent of ChatGPT personalization or memory.

Regression fixtures cover gate completeness, patch digest matching,
revocation, tamper detection, stale checkpoints, sensitive-field omission,
duplicate handling and consistency with the current robot graph.
These tests have not yet been executed in the connector environment.


## TDR-07: release-readiness checkpoint (2026-11-30)

The dependency-policy checker previously assumed .github/workflows exists.
It now reviews YAML in both active and paused workflow directories, enforces
one immutable commit per action across both, and fails if neither contains
workflow files. No workflow has been enabled or moved.

Focused local validation used Python 3.13.5 and pytest 9.0.2. The following
four local source copies were verified byte-for-byte against the Git blob
identifiers on the review branch:

- scripts/repair_history.py: 3ddb064a5080351ed8bb3fcffec539fdef134c25
- tests/test_repair_history.py: 47cc18e258e28ecd22fc83296d09b4b23b9d029e
- scripts/check_dependency_policy.py: 9eb80cb4566aa3e97c020c2cbdf730c41adaa1c3
- tests/test_dependency_policy.py: b6d1dad0204659196eab71b2381fcb36b5b24b15

```sh
python -m pytest tests/test_dependency_policy.py tests/test_repair_history.py -q -k 'not graph_contract'
# 15 passed, 1 deselected
```

The graph-alignment test was excluded because the complete checkout was
not available in the local runner. These focused tests use synthetic
fixtures and are not a successful dependency installation or CI result.
The available runner has uv 0.10.0 rather than the mandated 0.13.5, lacks
Python 3.10 and 3.12, and cannot resolve github.com directly. No generated
candidate lockfile or successful matrix evidence exists from this run.

### Release checklist (all remaining items required)

1. Bring the review branch up to date with main using a reviewed merge
   or rebase; review concurrent Cycle 10+ changes.
2. In an isolated, credential-free Linux checkout with network access
   to approved package indexes, install the pinned uv compiler and all
   three supported Python interpreters; run the documented robot command.
3. Require candidate-ready-for-review and successful results for every
   graph node, verify the patch digest, inspect the dependency-only diff,
   and apply the patch against the recorded base on a separate branch.
4. Run the complete repository CI policy (including Bandit and publication
   boundary checks, which are not covered by the robot's pip-audit gates)
   and provider SDK compatibility checks. Keep operational workflows paused.
5. Record the fresh evidence and retain a separate ledger head checkpoint.
   Review the SDK release notes, transitive changes, vulnerability reports,
   and any additional current-main tests before human merge approval.

This is a partial validation checkpoint, not release authorization.


## TDR-09: integrated verification evidence (2026-11-30)

Synchronization PR #113 integrated pinned main 6d468f4fa567b0338843b8e92e886d0b38f721cb
into the draft TDR review branch at 46b12c9fdda0859d00a5f2f303ab3fde42b1e510.
All four incoming Cycle 13 files matched their source Git blobs. All 21
HedgeOps input pins declared by tools/unified_verification.py matched the
integrated commit's corresponding file blobs. This checks source identity,
not the execution of the full unified acceptance profiles.

Fresh local source-slice execution on Python 3.13.5:
- Dependency-policy suite: 10 passed.
- Repair-history suite: 5 passed; graph-alignment test deselected.
- Unified verification runner boundary suite: 5 passed, zero skips.
- Total: 20 passed, zero failed, one deselected.

The four TDR-07 source/test blobs listed above still match this integrated
commit. The two additional local files were verified by git hash-object:
- tools/unified_verification.py: ab303a39e1f585dbd7080dd97fb4b4c35da2d9f4
- tests/test_unified_verification.py: 742f1a47a826d4cb56555ca1175f483d8185496e

Commands executed from separate trusted local source slices:
```sh
python -m pytest tests/test_dependency_policy.py tests/test_repair_history.py -q -k 'not graph_contract'
python -m unittest discover -s tests -p test_unified_verification.py -v
```

The existing Cycle 13 historical profile results (87 baseline and 92 local
patch candidate executions, plus five runner tests) are not fresh TDR-09
profile execution results. The exact synthetic archive and complete
MathOS/HedgeOps source slices are unavailable locally.

### Independent release evidence lanes

1. Dependency candidate: run TDR with uv==0.13.5 and Python 3.10/3.12/3.13.
   Require fresh successful gates, matching evidence/patch digests, review
   generated dependencies and execute complete CI/security policy.
2. Unified scoped acceptance: follow docs/UNIFIED_VERIFICATION_CYCLE13.md
   with the exact synthetic archive and trusted MathOS baseline and local
   candidate. Keep its pinned source hashes and HOLD decision intact.
   This is a scoped regression check, not a dependency installation test.
3. Independent review: preserve all native proof, commercial and operator
   authorization boundaries. Neither lane waives the other or grants
   commercial, trading or production approval.

The inspected manifest still declares openai>=3.42.1,<4; both reviewed
locks still pin openai==3.46.0. The development lock retains separate
filelock pins for Python below 3.11 and Python 3.11+. No target 3.57.0
lockfiles have been generated. The runner still lacks uv 0.13.5,
Python 3.10/3.12 and direct GitHub DNS access; no packages were installed
or workflows activated. PR #104 remains a draft. Deployment HOLD.
