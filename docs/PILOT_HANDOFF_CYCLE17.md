# Cycle 17 — Pilot delivery rehearsal and technical handoff (2026-11-30)

## Observed result and scope

MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 and HedgeOps main
81c2f1a85c7db1a822cdd9e4471eaf862ac605a6 inspected. The Cycle 16 runner
and its test file match their published Git blob identifiers.
A fresh full checkout attempt failed DNS; no package installation.
No new product code or native patch integration in this cycle.

Using the trusted previously verified source slices, Python 3.13.5,
the baseline-only unified verification, separate framework tests,
fresh release build, exact release replay and manifest check all passed.
[Raw measured rehearsal](pilot-delivery-rehearsal-cycle17.json) records
monotonic wall timing and child process CPU time where available.

| Stage | Wall seconds |
|---|---:|
| Unified baseline verification (101 tests) | 14.805151189 |
| Framework tests (7 tests) | 2.744231008 |
| Fresh release generation | 0.856112836 |
| Exact release replay | 1.087975883 |
| Manifest and HOLD check | 0.000772162 |
| End-to-end measured script | 19.496105039 |

108 tests passed; no skips in executed suites. The candidate was not rerun:
the proposed service uses the upstream baseline, whose known native
entailment type defect remains open. The locally tested patch is separate.
The fresh 28,342-byte six-entry archive equals the prior synthetic release
byte-for-byte; all five manifest-listed hashes and lengths checked.
Release SHA-256:
03e97b86e68c2303c80ab671d485872eedc534961b1f99552b6dce16345883b6
Baseline-only report digest:
d941fb5cd8daaab7775439409e158d6119ddfcc05ea1be7c23d8b7e6841eb639

This is one automated local rehearsal, not representative customer work,
a performance distribution, actual human delivery time, or compute billing.
No actual labor, compute costs, revenue or realized margin measured.

## Technical handoff: independent reviewer procedure

Use complete trusted checkouts on an approved host (or label a pinned
source slice as such), an approved Python/Git environment, private output
directory and synthetic inputs only. Review the source and provenance pins.
No package installation, network access or deployment is authorized here.
From HedgeOps root:

    python tools/unified_verification.py --mathos ../MathOS --archive /tmp/preview-cycle9.zip
    python -m unittest discover -s tests -p test_unified_verification.py -v
    python tools/offline_release.py --mathos ../MathOS --output /tmp/pilot-preview-new.zip
    python tools/offline_release.py --mathos ../MathOS --verify /tmp/pilot-preview-new.zip

Use a new output path, compare the fingerprint above, and only inspect the
archive after exact verification. Record environment, exact revisions,
test logs, observed wall/CPU time, failures, deviations, source licensing
and the reviewer's attributable conclusions. Include negative results.
The complete checkout, installed SBOM, Lean, browser, legal/rights,
production isolation and independent review remain open. Do not treat
a replay or a hash as independent approval or a mathematical proof.

## Private customer value validation worksheet (blank evidence requirements)

No customer records belong in this public repository. Prepare a private
record only after authorization and appropriate rights/privacy agreement.
Suggested fields, not collected data:

| Evidence | Required observation | Status |
|---|---|---|
| Buyer problem | Concrete failed or costly computation, buyer role, current alternative; 3–5 voluntary interviews when authorized | Unverified |
| Value baseline | Prior review effort, elapsed time, failure/rework rate; define comparable task and measurement units | Unverified |
| Pilot outcome | Agreed input/source inventory, commands, finite results or documented negative/inconclusive findings, discrepancy/limitation register | Synthetic rehearsal only |
| Customer acceptance | Named accountable reviewer privately confirms agreed artifacts and limitations received | Unverified |
| Willingness to pay | Explicit request for a scoped proposal at an explicit price | Unverified |
| Delivery economics | Actual operator minutes, measured billable compute, expenses, fees, refunds and overhead; no substitution of automated time for labor | Unverified |

Proposed value calculation for comparable tasks: baseline labor minutes
minus observed customer-task labor minutes, multiplied by an agreed labor
rate; separately document rework avoided and any added costs. Do not infer
savings from the 19.50-second automated run. Use the existing USD 750
proposal and USD 25 compute ceiling only as hypotheses until approved.

## Decision register

The four immediate manual evidence tasks remain full installation,
buyer problem, rights/privacy and measured cost/capacity. The synthetic
rehearsal is a technical sub-deliverable only; no commercial gate is closed.
Before any actual pilot obtain independent review, signed scope, rights
and privacy clearance, explicit spending/delivery approval, and a cost
ceiling. After actual delivery record customer acceptance and reconcile
collections, fees/refunds and realized costs. No revenue claim from quotes
or invoices. No people assigned, contacted or enrolled.

Stop speculative feature development; request specific evidence or fix
a demonstrated defect. All 13 native commercial gates open; launch HOLD.
No paid APIs, scheduling, deployment, payment collection or external outreach.
MathOS upstream unchanged; existing automation remains a potential exposure.
