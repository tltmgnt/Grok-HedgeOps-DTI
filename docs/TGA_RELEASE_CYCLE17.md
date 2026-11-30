# Cycle 17 — Offline TGA review and reproducible synthetic package

Release status HOLD. The Cycle 9–16 draft stack remains unmerged.

## Interface

Run from a trusted checkout of the draft candidate:

    python -m tools.tga_review run request.json > report.json
    python -m tools.tga_review replay request.json --report report.json
    python -m tools.tga_review build tga-synthetic.zip
    python -m tools.tga_review verify tga-synthetic.zip

For local TECT mode, add --root /path/to/trusted/artifact/root to run and
replay. Never supply an untrusted root or publish private review inputs or
outputs. The CLI is manual, offline and separate from the browser workbench.

Modes: metadata (model, events, asof, resources), tect (same fields plus
register and bindings), structural (model), persistence (matrix). Include
mode in every request. Metadata mode uses asserted evidence references only;
TECT mode additionally checks the existing local register and artifact
hashes. Both project the graph into bitset exact completion/blocking sets.
Optional resources is null or an object with tasks, mandatory, budget,
used and reserve; routes come from the solver, not the caller. Mandatory
obligations must still be fully declared by the caller. Estimates must
cover exactly the candidate task union. No authorization is granted.
Structural and persistence modes remain separate diagnostics with no
automatic interpretation as evidence gaps.

Request limit 512 KiB, report/archive limit 4 MiB; original engine bounds
remain in force. Duplicate JSON keys and nonfinite constants fail closed.
The new CLI replay compares canonical serialized JSON, distinguishing
booleans from integers and integers from floats. Earlier direct module
replay helpers use Python equality and still need a type-hardening audit;
use the new strict wrapper for these modes. The native MathOS adapter is
not exposed by this CLI and the existing workbench is unchanged.

## Synthetic package

The archive contains three fixed input/report pairs (temporal review and
planning, parity recovery, square persistence) and a manifest with SHA-256
and sizes. It does not include source code, private evidence, a hosted UI,
a native MathOS runtime, or distribution clearance. No operator files
are copied. Verify regenerates and compares exact bytes without extracting
an untrusted archive. Exclusive same-directory hard-link publication avoids
overwriting existing files. Trusted output directory required; no directory
fsync or crash recovery guarantee. Cross-platform testing pending.

## Observed local validation

Python 3.13.5 isolated retained Cycle 9–16 slice plus new code:
52/52 tests passed in 0.238 s (six new tests); native TECT self-test passed.
Synthetic ZIP built and verified: 9203 bytes, SHA-256
cec110b038bbc65906628cd1115dc8287fc6514e050fd78b70e87bdfdc2ccfcc.
New tested Git blobs: a0a7f72f4686881bf348e8084276f9b30dd00bfa
and 598f2109676bb7c1c00fbc6adba651bdd7088729.

Full clone still fails local GitHub DNS. Main advanced to
0fd3da25e6923acf8d65b5cd833e015e5b2ba79b, including changes to the existing
MathOS workbench verification and separate commercial acceptance tooling.
No main changes were overwritten; this PR is stacked on Cycle 16, not
rebased. Full suite, native pinned-checkout integration, external library
comparison, independent reproduction and review against current main remain
release blockers. No trading, deployment, spending, workflow or commercial
gate changes. No actual release published.
