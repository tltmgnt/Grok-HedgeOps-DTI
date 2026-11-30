# Cycle 11 — Native technical acceptance (2026-11-30)

## Scope and source integrity
MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 inspected; native source
and tests retrieved from workbench pin 65f3925ea9c98acc8b54774c72d4300766ffdbf3.
All ten native files below matched their exact pinned Git blob IDs and the
corresponding entries in the inspected current main tree. No native code
changed. HedgeOps baseline 397684c5233b99ba49ad36b029e2ea159c5c97d6.

| MathOS path | Git blob |
|---|---|
| mathos/__init__.py | 37b1ba7c0c2e6677257366161ed3ea246cb023c8 |
| mathos/proof_analysis/__init__.py | da931c71db368742084f00bb0eb7d2b70337b0dd |
| mathos/proof_analysis/gap_analysis.py | b2f313d296b9f9627877763dab6a065e2e039585 |
| mathos/proof_analysis/certification_audit.py | 92dc9dd29c34241ef3b6234d50dea7a396324246 |
| mathos/proof_analysis/tga_engine.py | 669686b761d91f6da4ad29f87b29ec280b346627 |
| mathos/proof_analysis/tga_level6.py | a52b78dc1feed6a0f25d3524848f87a89965e6c4 |
| mathos/tga_theorem.py | 3a4fae297d66fd3fd7b7c2a6a6dd9d5e8c162dd1 |
| tests/test_proof_gap_analysis.py | 5ff68df827c9e24cd34e21a2aea3ecd7fce15b70 |
| tests/test_proof_tga_level6.py | 8b2211fc8da104983e2c1098bed11de3bc1f1262 |
| tests/test_tga_theorem.py | 01a12a95dc3d199d799ce1f7a247484990c3eb6a |

Full checkout unavailable: git ls-remote failed DNS. Lean and Lake absent.
No packages installed. Python 3.13.5, standard library scoped path.
No installed dependency SBOM or vulnerability clearance claimed.

## Observed native tests
28 original native unittest methods passed (14 proof-gap/exact TGA, 14 finite
entailment including CLI roundtrip). Native certification regression seed
173 checked 1,000 graphs / 19,814 assignments. Seven native model reports
passed the finite oracle (32 assignments across those seven) and replay.
All seven modeled target routes remain blocked, including the independent
Poincare reconstruction; the published external result is not newly proved.
No theorem or Lean kernel certification.

## Defect and fix
Reproduced acceptance of numeric 0 in place of Boolean false in HedgeOps
workbench report comparison. Python dict equality treats these as equal.
Changed the comparison to sorted compact JSON with nonfinite values
disallowed; the actual fresh expected packet is still natively replayed.
Three new tests passed: Boolean/integer/float mismatch, nonfinite rejection,
and all seven actual native presets with correct and altered reports.
No actual HTTP server, browser, pinned-checkout loader or original
test_tga_workbench.py suite run. The new native test explicitly injects
trusted modules rather than bypassing the checkout check in production.
The original MathOS finite-entailment verify() separately accepts numeric
0 substituted for kernel_checked false; observed with a one-open-leaf
model. That upstream schema-strictness issue remains open (no MathOS
write to avoid CI); its returned certification flags remain false.
The native exact TGA replay rejected a rehashed Boolean-to-number change.

## Reproduction
From MathOS trusted checkout, for the three original suites:

    python -m unittest discover -s tests -p 'test_proof_gap_analysis.py' -v
    python -m unittest discover -s tests -p 'test_proof_tga_level6.py' -v
    python -m unittest discover -s tests -p 'test_tga_theorem.py' -v

From HedgeOps trusted checkout:

    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p test_tga_report_types.py -v
    python tools/enterprise_acceptance.py --mathos ../MathOS --archive /tmp/preview-cycle9.zip

All 56 previously designated commercial tests reran successfully, with
zero skips and the unchanged acceptance report digest
48cd80486b80684ab8da1cd011459928cb5151096d28b07132841920e1323cfc.
Total distinct test methods executed this cycle: 87 (56 commercial,
28 native, three new workbench). The Cycle 10 runner's explicit suite list
remains 56; native and workbench tests are separate acceptance commands.
Native dependencies on this slice are standard library only; full application
dependency resolution, installation, browser/Lean, and independent technical
review remain unverified. No actual commercial gate closed, launch HOLD.
No paid APIs, new scheduling, payment collection, deployment or outreach.
