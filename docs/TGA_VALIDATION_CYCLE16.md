# Cycle 16 — Comparative validation and consolidation

Status: draft research candidate, HOLD for release. This is not independent
scientific validation, deployment authorization or commercial acceptance.

The seven prerequisite draft PRs #102, #103, #105, #106, #107, #108 and #109
are stacked and unmerged. Review in order; retarget downstream branches as
needed after merging prerequisites. Do not merge automatically. Preserve
existing execution, evidence promotion, budget and workflow boundaries.

## Reproduction

From a trusted full checkout of the candidate, run:

    python -m unittest discover -s tests -p 'test_tga*.py' -v
    python evidence_tect/check.py --self-test
    python -m tools.tga_compare --mathos ../MathOS --repetitions 5

The final command requires the existing pinned MathOS checkout
65f3925ea9c98acc8b54774c72d4300766ffdbf3 via the workbench loader.
It checks agreement on both minimal completion and blocking sets and reports
median elapsed milliseconds for five runs by default. A disagreement or
resource error fails rather than returning a successful comparison.

## Observed local results

The local environment could not resolve github.com for a full clone.
Retained Cycle 9–15 source/tests and the native local TECT checker were
assembled into an isolated package. All 15 Git blob hashes matched the
published objects. Python 3.13.5: 43 prior methods passed (0.193 s);
with the three new cross-module methods, 46 passed (0.231 s).
Native TECT self-test also passed. Cross-module tests connect temporal
events, TECT projection, bitset completion/blocking sets and budget planning,
including alternative routes, mandatory review and tampered artifacts.

The pinned native MathOS tga_engine.py was materialized from its fetched
source and verified against Git blob 669686b761d91f6da4ad29f87b29ec280b346627.
The local comparison called its actual solve and minimal_blockers functions
with compatible SimpleNamespace claim records, not the full MathOS package
or pinned-checkout loader. Twelve synthetic fixtures (AND, OR, AND of paired
ORs at 4, 8, 12, 16 leaves) agreed in all five repetitions each.
The benchmark CLI with the native Claim class is provided but not run.

Observed median milliseconds (native solve + blockers vs bitset full report):

| Fixture | Native | Bitset |
|---|---:|---:|
| and-4 | 0.042604 | 0.049284 |
| or-4 | 0.039439 | 0.041101 |
| paired-4 | 0.070797 | 0.054332 |
| and-8 | 0.066159 | 0.156355 |
| or-8 | 0.076295 | 0.141513 |
| paired-8 | 0.456336 | 0.225949 |
| and-12 | 0.144657 | 1.848968 |
| or-12 | 0.129735 | 1.727095 |
| paired-12 | 5.207646 | 2.326105 |
| and-16 | 0.188864 | 29.046829 |
| or-16 | 0.211748 | 24.971895 |
| paired-16 | 76.331784 | 31.898415 |

These timings include different API overhead, a fixed execution order,
and no randomized warm-up, confidence intervals or external hardware runs.
They are illustrative, not a general performance claim. Keep the native
antichain solver as primary: its sparse-route performance is better in
these fixtures. The bitset oracle is a complementary bounded check,
especially for denser antichains. No automatic solver switching is added.

## Release blockers

- Review and integrate stacked drafts against current main, then execute
  the entire repository suite and existing decision-topology/MathOS tests.
- Run the provided comparison with the actual pinned MathOS checkout and
  native Claim type; verify end-to-end native adapter and replay paths.
- Independently reproduce the results; compare homology with an external
  library and assess perturbation stability on preregistered fixtures.
- Validate cross-repository ResearchOS contracts and actual evidence origin;
  declared provenance is not authentication.
- Validate against conventional baselines and appropriately scoped external
  datasets before scientific or market-performance claims.
- Keep commercial acceptance, workflows, deployment and trading authority
  unchanged. This draft does not constitute an approved release.

Structural recovery and persistence are separate mathematical diagnostics;
no unsupported semantic mapping between them and proof/evidence gaps is
introduced. No new dependency, runtime automation or spending permission.
