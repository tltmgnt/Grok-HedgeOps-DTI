# Cycle 21 — Controlled baseline and stability benchmark

Release HOLD. Synthetic results only. No empirical market dataset, independent
review, external homology package or fitted model was used.

## Reproduction

    python -m tools.tga_benchmark
    python -m unittest discover -s tests -p test_tga_benchmark.py -v

The benchmark uses six-vertex K3,3 and triangular prism graphs. Assign edge
weights 10 and nonedge weights 30; threshold 20. Both have nine edges, one
component, degree sequence (3,3,3,3,3,3), and graph cycle rank four. K3,3 has
zero triangles and four long H1 bars [10,30); the prism has two triangles
and two such bars. Long means lifetime strictly greater than 10 ticks.
The filled triangles remove two independent graph cycles in the flag complex.

The weak graph feature signature cannot distinguish these fixtures. Triangle
count can, as can long H1 count. Thus no incremental benefit over the stronger
conventional baseline is established. The fixtures were deliberately chosen
and are not a population sample or independent holdout.

Two fixed seeds 2101 and 2102, 30 perturbations per family per seed. Each
symmetric off-diagonal weight independently changes by an integer in [-2,2];
the threshold graph is unchanged by construction. All 120 perturbations
retain long H1 counts and graph features; all 240 dimension-specific H0/H1
barcode matching checks satisfy bottleneck distance <= 2 ticks. The reference
matching handles finite bars, diagonal deletion, and essential bars, using
augmenting paths. This is a bounded fixture check, not a new stability proof,
external software comparison or general perturbation study.

Observed local retained source slice: five new tests passed (0.104 s);
73/73 consolidated tests passed (8.439 s). GitHub DNS still blocks full
clone. Python 3.13.5. New tested source/test blobs:
8150d833ad6ecfbff70cfc0d310a90685369db34 and
5011312bac1fc072e73fc9f33e32c3551b89a9d9.
Deterministic CLI JSON SHA-256:
5441cacfbe526db799d6b0ebdda4afe5df0ff93566c15946058c0ea68cc6db0c.

## Proposed empirical protocol (not yet registered or executed)

Before accessing evaluation outcomes, a maintainer and independent reviewer
must register a dated protocol and immutable dataset manifest. Use licensed,
point-in-time archived evidence with known_at, original timestamps, source
family and independent, blinded labels of actionable evidence gaps. Record
coverage/exclusions and missing labels. Do not use live ingestion, paid
providers, private evidence or trading data without separate authorization.

Define the primary endpoint as held-out average precision for independently
labeled actionable gaps. Compare identical train/test splits and features:
metadata-only; conventional graph statistics including triangle counts,
clustering and threshold-sweep graph summaries; then the same baseline
plus H0/H1 persistence features. Fix model family, tuning budget, weights,
distance definition, candidate selection and missing-data policy before
opening the holdout. Split chronologically with an embargo and no source
family crossing folds; avoid retrospective source availability. Record
sample sizes, label agreement and paired uncertainty intervals clustered by
source family/time block. Predefine minimum useful effect and error/cost
tolerance with the reviewer. Report negative results and do not retune on
the test set. Separately compare resource prioritization to cost-only and
mandatory-review-preserving baselines using prospectively recorded completion
costs and blinded outcomes. Report wall time and peak memory under equal
API scope. This plan is a draft, not a claim of preregistration or evidence
that TGA predicts market returns.

Full repo and real pinned-checkout acceptance remain open. Preserve current
main's commercial verification changes, all workflows, spending, trading
and execution boundaries. No release or commercial gate closed.
