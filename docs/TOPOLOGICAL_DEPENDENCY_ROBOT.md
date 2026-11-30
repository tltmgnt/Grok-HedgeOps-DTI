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
