# Cycle 19 — Consolidated TGA research candidate

Release HOLD. This candidate is based directly on main at
a75777db0a4822831027d2f3b889370e4ce632cd, using the final versions of the 29
added files from the ten Cycle 9–18 drafts ending at
352bb16b3aac9adddcc70af8b2714372dd179b01. Comparing both histories with
their original base 9c784cdd011f1daaf5d1c52c1518098310359f76 found no
overlap between the 29 added paths and 20 paths changed on main. Existing
main files are preserved. The previous PRs #102, #103, #105–#110, #112 and
#114 are retained for review history. Review this aggregate candidate
instead of merging both it and the earlier stack. No PR is closed here.

## Scoped verification

From a trusted checkout, run:

    python -m tools.tga_candidate_verify
    python -m tools.tga_candidate_verify --native-engine ../MathOS/mathos/proof_analysis/tga_engine.py
    python -m unittest discover -s tests -p test_tga_candidate_verify.py -v

The verifier stages exactly 20 pinned source and test files into a temporary
directory, bounds each read to 1 MiB, verifies Git blob fingerprints and
records SHA-256. It runs the 59 existing scoped TGA tests (no skips allowed),
local TECT self-test and fixed synthetic archive digest check. Optional
native comparison uses the exact pinned tga_engine.py source with compatible
SimpleNamespace claims on 12 fixtures. No timings enter the report. Subprocesses
have a 120-second timeout each and restricted inherited environment; this is
not a sandbox or a general hostile-code execution facility. Trust the source
checkout and local Python installation; source pins do not authenticate
authors. The four verifier regression methods run separately to avoid
self-referential pinning.

## Observed local results

All 20 staged files matched the expected Git blob hashes. The pinned suite
passed 59/59, TECT self-test passed, and 9203-byte synthetic archive digest
remained cec110b038bbc65906628cd1115dc8287fc6514e050fd78b70e87bdfdc2ccfcc.
The optional native source comparison passed 12/12. Full retained TGA slice
plus new verifier tests passed 63/63 in 8.035 seconds, including source pin
mismatch, oversized input, path escape and deterministic report generation.
New verifier/test Git blobs: f7fb48cf5b6a138fb920dc44b2f6c8aad5475d1a and
f639083313c84b6545adaaa3fe7e4505f169ab49.
Observed native-inclusive report SHA-256:
65fb781f2cbe1ec2f9fe2d5c17b2b633549c3a720585d8beb7c7a738aa892219.

## Acceptance boundaries

Local GitHub DNS still prevents full clone. This is a scoped source-slice
run, not the full integrated candidate test suite. No real pinned-checkout
loader execution or full native Claim/workbench/decision-topology adapter
test was performed in this cycle. Existing tools/unified_verification.py
and commercial acceptance contract remain unchanged. Run them and full
repository tests separately in a trusted environment. External homology
comparison, broad adversarial testing, canonical ResearchOS integration,
independent reproduction and distribution clearance remain open.
No workflows, deployment, trading permissions, spending or commercial
gates change. No release or formal certification.
