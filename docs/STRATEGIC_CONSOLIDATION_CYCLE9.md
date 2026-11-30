# Cycle 9 — Strategic architecture consolidation (2026-11-30)

## Decision and scope
Inspected MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 and HedgeOps
main 9c784cdd011f1daaf5d1c52c1518098310359f76. Local source slices matched
the native and existing wrapper Git blob IDs inspected. No full clone or
installation was performed. MathOS remains the mathematical engine; HedgeOps
provides the advisory evidence boundary and integrated offline packaging.

The release builder previously generated a review separately from its
rendered demo, then wrote three artifacts to a temporary directory and
reconstructed them again for audit. The demo now returns a reviewed bundle
containing evidence, scope scenario and rendered HTML; the audit reconstructs
a second reviewed bundle independently and compares bounded serialized input
bytes (canonical JSON semantics, exact HTML). The release uses this in-memory
audit directly. Public CLI interfaces, prior replay checks, report schemas,
fixed archive contents, output publication and HOLD remain unchanged. No
caller-supplied expected values or persistent cache. Separate reconstruction
is software replay, not independent human review or independent implementation.
No new dependencies; the scoped path remains Python standard library and
pinned native source files. Full application dependencies remain unresolved.

## Portfolio rationalization
- Lead offer: REMETHEON scoped reproducibility and gap review, proposed USD
  750, one finite computation. No validated demand or actual margin.
- Retain MathOS finite TGA/replay and HedgeOps advisory safeguards as engines,
  not separately marketed production products.
- TECT-X research/curriculum remains an exploratory local capability; no
  education product launch or distribution rights inferred.
- Defer subscriptions, institutional licensing, broker integrations, hosted
  service and new speculative engines pending real evidence and authorization.
- Prefer customer discovery, trusted full installation, rights/privacy and
  independent review over additional synthetic-feature accumulation.

## Paired benchmark and local validation
Python 3.13.5; one local process, both variants warmed up, 15 alternating
paired trials. Exact prior Cycle 8 wrappers loaded separately, common
unchanged native sources and commercial oracle. Timed full release build
only, excluding publication and instrumentation. All 30 timed outputs
matched the existing 28,342-byte ZIP exactly.

| Metric | Cycle 8 baseline | Consolidated |
|---|---:|---:|
| Median wall time | 94.348 ms | 61.738398 ms |
| Median process CPU time | 94.198852 ms | 61.737444 ms |
| Review build invocations | 6 | 4 |

Wall reduction 34.56%; CPU reduction 34.46%; review calls down one third.
These observations do not generalize to other workloads or actual cloud
bills. No financial savings or competitor superiority established.

52 scoped regression methods passed (46 prior, six new; 1.783 s observed).
New tests cover bounded exact input mapping, separate bundle reconstruction,
mismatch and replay failure rejection, identical file and byte audit results,
and JSON formatting semantics with distinct artifact fingerprints. CLI
build and verification passed. Output byte-identical to Cycle 8:
03e97b86e68c2303c80ab671d485872eedc534961b1f99552b6dce16345883b6

Reproduce with trusted source slices/full checkouts and Python:
    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p test_release_consolidation.py -v
    python tools/offline_release.py --mathos ../MathOS --output /tmp/preview-cycle9.zip
    python tools/offline_release.py --mathos ../MathOS --verify /tmp/preview-cycle9.zip

Full repository suites, browser/Lean, installed SBOM, asset rights,
independent review, production isolation and actual buyer validation remain
unverified. All 13 actual commercial gates remain open. MathOS upstream
unchanged; no paid APIs, scheduling, deployment, payments or outreach.
