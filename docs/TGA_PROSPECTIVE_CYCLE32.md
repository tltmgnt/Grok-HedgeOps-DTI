# Cycle 32 — Prospective benchmark infrastructure

Release HOLD. This is a bounded, offline two-phase evaluator, not a
preregistered study or evidence of real-world effectiveness.

## Freeze and evaluate

The dataset JSON has exactly protocol, train, holdout. Protocol fields:
schema tga-prospective/1, cutoff, freeze_at, end (canonical UTC timestamps,
strictly ordered), embargo_days (1–365), min_families (10–64),
min_delta_ppm (1–1000000), train_sha256 and holdout_sha256 (canonical
tga_core.fingerprint of the respective ordered row arrays).
Each split contains 1–128 records. Both training classes are required.
Each row has id, family, forecast_at, features_known_at, metadata_ppm
(two predeclared integer features in [0,1000000]), and matrix (2–8
vertices, existing bounded symmetric dissimilarity contract). Train rows
also have outcome (integer 0/1) and known_at. Holdout rows must contain
no label fields. IDs must be globally unique and declared families cannot
cross splits; at most 64 holdout families. Features must be known by the
forecast; training outcomes strictly after their forecast and by cutoff.
Holdout forecasts must be at least embargo_days after cutoff and no
later than freeze_at. Holdout labels are a separate ID-keyed object with
outcome and known_at, complete coverage required; every label must be
known strictly after freeze_at and by end. Missing labels fail closed;
do not silently exclude unresolved cases.

Before holdout outcome access, retain the protocol hash and prediction
packet hash with an independent reviewer, together with reviewed commit,
target/adjudication definition, feature/source definitions, eligibility,
licensing, splits and planned cost/error limits. A hash alone does not
authenticate a timestamp, an adjudicator or provenance; the program
cannot prove absence of leakage or prevent retrospective rewriting of
both inputs and external lock values. Declared family separation does not
detect aliases, related events or duplicate matrices across families.
The protocol hash binds data manifests, not an external registry or
reviewed code identity. The reviewer must preserve the exact commit.

    python -m tools.tga_prospective prepare dataset.json --protocol-sha PROTOCOL_HASH > frozen.json
    python -m tools.tga_prospective evaluate dataset.json --protocol-sha PROTOCOL_HASH --frozen frozen.json --freeze-sha FROZEN_HASH --labels labels.json

The second phase strictly recomputes the first, comparing the entire packet
and expected independently retained hash before reading label values.
JSON inputs are limited to 1 MiB per file, with duplicate-key and nonfinite
constant rejection. Stdout is advisory only; no execution authority.
Run only on trusted local inputs; no new services or provider access.

## Fixed comparisons

Metadata: two caller-defined normalized features. Conventional: metadata,
vertex count divided by 8, and at each fixed threshold 250, 500, 750:
edge density, component fraction, triangle density, transitivity, maximum
degree, normalized squared-degree sum and normalized graph cycle rank.
Augmented: identical conventional features plus normalized positive H1
bar count, maximum finite duration and total finite duration from the
existing rank-checked persistence engine. All features are integer
millionths. Same fixed linear ranking rule for each model: feature
weights are positive-class sums times negative count minus negative-class
sums times positive count; dot product gives an integer score. No tuning
or holdout label fitting. This is a deliberately simple learner and
restricted conventional baseline, not an exhaustive graph-ML comparison.
Stronger weighted graph statistics, adaptive threshold baselines and
separately controlled learners still need prospective comparison.

Primary endpoint row-level average precision (non-interpolated, tie
groups processed together), augmented minus conventional; metadata is
descriptive. A deterministic paired cluster bootstrap samples the same
declared families with replacement for both scores, 1000 replicates,
seed 3201. Exact rational arithmetic for AP and the acceptance comparison.
Criterion met only when the nearest-rank 2.5th percentile of differences
strictly exceeds the locked min_delta_ppm/1000000. If too few families,
single-class holdout or ANY degenerate replicate, return INCONCLUSIVE;
otherwise report CRITERION_MET or CRITERION_NOT_MET. This strict policy
may have low power for rare outcomes. The bootstrap is conditional on
fixed training and forecasts and assumes exchangeable independent
families; coverage is not validated. It does not refit or account for
unmodeled dependence. Numeric success never changes release or validity
flags, and the full proposed Cycle 31 empirical protocol still requires
independent approval.

## Synthetic demonstration and observed checks

The fixture in tests/test_tga_prospective.py contains 20 training and
24 holdout rows across disjoint declared families (12 holdout families).
A square has side weights 100 and diagonal weights 150 or 200; the
synthetic outcome is deliberately determined by diagonal weight. At
the three fixed thresholds both graphs are complete and conventional
features tie. H1 durations distinguish them. A baseline using maximum
edge weight or finer thresholds could also distinguish them. Repeated
graph matrices and invented labels make this a mechanics test only.
AP metadata 0.5, conventional 0.5, augmented 1.0. Paired delta and
lower percentile both 0.5; all 1000 replicates valid. A stricter delta
of 0.5 fails; insufficient families or all-positive outcomes yield
inconclusive. No incremental empirical value established.

Reproduce:
    python -m unittest discover -s tests -p test_tga_prospective.py -v

Observed Python 3.13.5: 6/6 new tests passed in 3.041 s, including
actual CLI subprocesses, tie semantics, weighted versus duplicated
rows, leakage-contract rejection, tampering and acceptance boundaries.
An additional local optional check compared 80 seeded integer-weighted
AP cases against scikit-learn 1.8.0 (tolerance 1e-12), all matched.
The optional comparison is not part of the committed six tests.
Local source slice contains only exact existing core and persistence
blobs (c6d8bbc1241a41b859ef4359d2e0e7ce81756942 and
05ca84b3a0092ab61e8a18e9f824e88f2bb3f3a3) and the new source/tests:
73cb30826e22964f833c4da957a6a4c534cc9598
ec184c172ee5ec2714f1d84f7e3fde9f267943fa

Synthetic protocol SHA256 740b6fe5104e79b70f296b916eea45460f68263ade39a40e2734e8686213b46c.
Freeze SHA256 af73145526ca57991d1d64ae55233076d8b06b45f28f87ac26a1aa330eeeabdc.
Evaluation SHA256 ebad49d36417b7f6e6e861fc79aee3ba18326a9d111be05813e57c4be5930e14.
The previous 129-test pinned profile and three opt-in external tests
were last verified in Cycle 31; they were not rerun in this new local
environment. Full clone still fails GitHub DNS. The new CLI is standalone;
old platform and pinned profile unchanged. Actual prospective data,
independent preregistration/reproduction, comprehensive graph baselines,
uncertainty validation, full regressions and release gates remain open.
No trading, spending, evidence promotion, workflow, main or deployment
changes.
