# Cycle 28 — Counterfactual topology explorer

Release HOLD. Bounded, hypothetical withholding after the existing metadata
or TECT projection. No evidence is revoked, modified or written. This is
not a causal counterfactual or an intervention on the native TECT register.

## Reproduce

The request contains review (existing metadata/tect review with resources
explicitly null) and withhold (1–5 distinct active projected external claim
IDs). The baseline is recomputed at the declared as-of timestamp, with
existing temporal and TECT checks. For TECT use the same trusted --root.

    python -m tools.tga_counterfactual request.json > scenarios.json
    python -m tools.tga_counterfactual request.json --report scenarios.json --output explorer.html

All subsets of the chosen premises are enumerated, including the empty
baseline (at most 32 scenarios). Each subset opens just those projected
premises. Full scalar support and exact bitset gap sets are recomputed.
The original model, register, and evidence files are not modified.
Minimal goal-disrupting sets are inclusion-minimal subsets of the chosen
premises whose withholding changes a supported baseline goal to unsupported.
A blocked baseline reports null; empty list means no chosen subset disrupts
a supported goal. These are model-relative cuts, not causal paths, full
native TECT dependency revalidation or proof that the evidence is true.
The graph may contain other active premises that were not selected.

The conservative aggregate assignment upper bound is baseline reachable
assignments times 3^k for k chosen premises, limited to 262144. Existing
bitset limits and 512 KiB request, 4 MiB report and 32 MiB HTML limits apply.
This is a work proxy, not a complete runtime or memory bound. Fail closed
on oversized results; no partial report. Resource planning is intentionally
excluded because the original route-specific cost estimates may not cover
new counterfactual obligations.

The HTML is an inert, expandable inspector of dependencies and scenarios,
with completion and blocking sets and full replayed JSON. It recomputes
the baseline, including artifact checks, before rendering, uses escaped
text and exclusive output. It is not a live graph editor; reopening the
export does not verify it. Keep sensitive reports local.

## Observed tests

Retained local source slice: 115/115 tests passed in 12.823 seconds
(including six new tests); native TECT self-test passed. Forty seeded
four-premise route models matched a separately enumerated hitting-set
reference. Alternative, joint and singleton cuts, baseline already
blocked, invalid/expired selections, aggregate budget, changed TECT
artifact, strict replay and escaped deterministic HTML tested. No browser
acceptance was run for this new explorer.

Synthetic fixture goal T = C OR B, C = A; active A and B. Withholding
either alone preserves support; both together disrupt T and require
either A or B to complete it again. Four scenarios. Report SHA-256:
cb6a898d802a57cda169dc144003c109263a5e648135fa2331c66f767e17d232
HTML 9255 bytes; SHA-256:
e457cd23f7088e3b2772b7f068c52f493d44e430aa748cd3ccf4e69b070efe8f
Tested source/test Git blobs:
a8ec0fe7c0bffffbb3b296f4648dd8442b45bba7
e07a517aa926802aa0ad5f770e2c2fdc6b9313ff

Full clone remains unavailable locally. Existing pinned 103-test profile
is unchanged; additional tests need separate execution. Full checkout,
actual native integration, independent review, empirical validation and
release acceptance are open. No workflows, spending, trading, deployment,
evidence promotion or commercial gate changes.
