# Cycle 10 — Enterprise acceptance dossier (2026-11-30)

## Scope and decision

Inspected MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 and HedgeOps
main 169ef8db4a0c9a06061478d15247a9991f415ba4. MathOS native demo/readiness
source blobs remain 29975817dd572de2dba552cf7c8db0d09369bc49 and
0f7c3c9271c923be14e5dbf074af4ed69685fc3d. Local tests used verified source
slices, not a full installation. Launch remains HOLD; no external evidence
authenticated and no actual commercial gate closed.

## Nine prior cycle evidence index

| Cycle | Documentation | Historical cumulative scoped tests |
|---|---|---:|
| 1 | [Pilot](COMMERCIAL_PILOT_EVIDENCE.md) | 5 |
| 2 | [Gap oracle](COMMERCIAL_REVIEW_CYCLE2.md) | 11 |
| 3 | [Product economics](COMMERCIAL_PRODUCT_CYCLE3.md) | 17 |
| 4 | [Enterprise onboarding](ENTERPRISE_COMMERCIAL_CYCLE4.md) | 23 |
| 5 | [Activation](COMMERCIAL_ACTIVATION_CYCLE5.md) | 29 |
| 6 | [Asset inventory](ENTERPRISE_ASSET_CYCLE6.md) | 34 |
| 7 | [Offline release](ENTERPRISE_RELEASE_CYCLE7.md) | 40 |
| 8 | [Optimization](OPERATIONAL_OPTIMIZATION_CYCLE8.md) | 46 |
| 9 | [Consolidation](STRATEGIC_CONSOLIDATION_CYCLE9.md) | 52 |

All nine documents and nine prior test files were identified in the
non-truncated baseline Git tree. Prior historical timing observations are
not new Cycle 10 benchmarks. Current acceptance reran all designated tests.

## Unified manual acceptance runner

    python tools/enterprise_acceptance.py --mathos ../MathOS --archive /tmp/preview-cycle9.zip

Use trusted complete source checkouts or the exact pinned test slice, a
trusted local Python interpreter and a previously generated synthetic archive.
The runner verifies the archive before running tests, supplies the MathOS
source path, requires the expected count of every designated suite, rejects
skips, failures, errors, expected failures and unexpected successes. Test
logs go to stderr; report JSON goes to stdout on success. Test counts are
explicit maintenance obligations when suites change. This is a manual
trusted-code test runner, not an isolation sandbox or a full repository audit.

Observed local Python 3.13.5 result: 56/56 tests across 10 suites, no skips,
four new tests. New tests cover missing test count, all non-pass categories,
preparation ordering and rejection of a bad release before testing.
The actual Cycle 9 archive reproduced byte-for-byte:
03e97b86e68c2303c80ab671d485872eedc534961b1f99552b6dce16345883b6
Acceptance report canonical digest:
48cd80486b80684ab8da1cd011459928cb5151096d28b07132841920e1323cfc

## Commercial acceptance topology

Native MathOS model remains unchanged: 13 open commercial gates, paid
pilot 8 open obligations, institutional 9, subscription 10. The new
preparation DAG separately orders the 11 existing launch criteria; this is
an authored workflow hypothesis and not a change to the native gate model.

Four immediate manual evidence tasks:
- Buyer problem: 3–5 distinct buyer interviews and a specific problem/role.
- Full installation: trusted full checkout with applicable regression evidence.
- Rights/privacy: actual dependency and asset rights, notices, confidentiality,
  permitted data processing and isolation.
- Cost/capacity: observed labor/compute costs, resource ceiling and capacity.

Then: willingness to pay follows buyer discovery; independent review follows
full installation. Signed scope requires willingness to pay, rights/privacy
and cost/capacity. Explicit operator approval requires signed scope and
independent review. Accepted delivery follows approved work; collected revenue
follows acceptance under this proposed sequence; realized margin follows
collection and measured costs. These are proposed ordering constraints,
not authenticated facts, procurement rules or universal business requirements.
Keep real evidence private. A quote or invoice is not collected revenue.

## Remaining blockers

The scoped synthetic release is internally reproducible. Full repository
installation, installed SBOM and vulnerabilities, Lean/browser suites,
production security, legal and ownership review, independent technical
review, actual customer evidence and profitability remain outstanding.
Prioritize the four immediate tasks instead of accumulating synthetic
features. No paid APIs, scheduling, deployment, payment or outreach.
MathOS unchanged; HedgeOps workflows remain paused.
