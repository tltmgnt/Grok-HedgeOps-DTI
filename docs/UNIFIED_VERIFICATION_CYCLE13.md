# Cycle 13 — Unified verification framework (2026-11-30)

## Decision and evidence
Inspected MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 and
HedgeOps main 0fd3da25e6923acf8d65b5cd833e015e5b2ba79b. Each of 12 baseline
MathOS and 21 HedgeOps scoped input file Git blobs matched the actual
repository trees. The candidate differs from the baseline in exactly the
two locally patched MathOS files documented in Cycle 12. No upstream
MathOS change. Full clones still unavailable (DNS).

New manual runner verifies exact Git blob identifiers, stages only
allowlisted bounded files in a fresh temporary directory per profile,
records SHA-256 fingerprints, requires the exact existing synthetic ZIP,
and reruns the commercial acceptance runner plus original native and
workbench tests in subprocesses. Child environments omit most ambient
variables and user site packages; this is not a security sandbox and
requires trusted source, interpreter, OS and Git. Source pins and expected
counts require deliberate maintenance when the release changes.
The runner itself and its five separate tests are trusted local code, not
part of the pinned source profile. No full checkout or HTTP/browser testing.

## Local observed results
Python 3.13.5, source-slice profiles:
| Scope | Upstream-source baseline | Local patch candidate |
|---|---:|---:|
| Commercial | 56 | 56 |
| Native | 28 | 33 |
| Workbench | 3 | 3 |
| Total | 87 | 92 |

Zero skips. The baseline still has the known certificate type defect;
the candidate tests its local correction. These overlapping profiles
are not distinct test-method counts. Five separate runner tests passed
(184 total successful test executions across both profiles and the runner).
They cover candidate file differences, allowlist staging/tampering,
outside symlink rejection, skipped/missing test detection and bad archive
rejection before execution.

Both profiles reproduce commercial acceptance digest:
48cd80486b80684ab8da1cd011459928cb5151096d28b07132841920e1323cfc
Existing ZIP SHA-256:
03e97b86e68c2303c80ab671d485872eedc534961b1f99552b6dce16345883b6
Unified report digest:
e19d468b444883a04971e4eb352607fda3bc458862cdf65bb5aa8eaa95cc1c5c

## Reproduce manually
From HedgeOps with trusted baseline MathOS checkout matching pins:
    python tools/unified_verification.py --mathos ../MathOS --archive /tmp/preview-cycle9.zip

For the candidate, make a separate trusted local MathOS copy and apply
the Cycle 12 patch following MATHEMATICAL_INTEGRITY_CYCLE12.md.
Do not push. Include both profiles:
    python tools/unified_verification.py --mathos ../MathOS --candidate ../MathOS-candidate --archive /tmp/preview-cycle9.zip
    python -m unittest discover -s tests -p test_unified_verification.py -v

JSON report goes to stdout, test logs to stderr. Expected counts are fixed.
Any source pin, archive or required test mismatch prevents successful
output. SHA-256 does not authenticate authorship or independent evidence.

## Remaining release integration gates
Upstream integration of strict certificate correction requires maintainer
review and assurance that existing MathOS CI will not violate cost limits.
Full checkout, installed dependency SBOM, legal rights, native Lean/kernel
verification, pinned-checkout loader and actual HTTP/browser verification,
independent review, buyer validation, signed scope and actual costs remain
outstanding. No theorem certification or commercial gate closure.
Launch HOLD; all 13 native commercial gates open. No new paid APIs,
scheduling, deployment, payment collection or outreach.
