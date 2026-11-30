# Cycle 33 — Adversarial benchmark and incremental value challenge

Release HOLD. Cycle 32's deliberately weak synthetic baseline is now
challenged with stronger conventional weighted features. The original
protocol and results remain unchanged. This is not a new independent
holdout or an empirical study.

## Frozen comparisons

Use the Cycle 32 dataset, protocol and separate label contract. Before
label access, independently retain the reviewed code revision, protocol
digest and new challenge freeze digest. The evaluator inherits the
original data/time/family checks, byte limits, complete label requirement
and strict replay. The challenge freeze contains all model parameters
and predictions and binds the original freeze hash. Code identity and
timestamp authenticity still require external attestation.

    python -m tools.tga_challenge prepare dataset.json --protocol-sha PROTOCOL_HASH > challenge.json
    python -m tools.tga_challenge evaluate dataset.json --protocol-sha PROTOCOL_HASH --frozen challenge.json --freeze-sha CHALLENGE_HASH --labels labels.json

The seven comparisons are fixed conventional, fixed conventional plus H1,
weighted conventional, weighted conventional plus H1, H1 only, weighted
decision stump, and weighted plus H1 decision stump. The weighted feature
vector extends the old conventional vector with sorted edge-weight order
statistics (padded to 28) and area averages over every observed edge-weight
interval in [0,1000] of component fraction, triangle density, transitivity
and graph cycle rank. No holdout-tuned threshold. The same class-mean
difference linear ranking rule is used for all five linear models.
The two stumps choose a single feature, training threshold and direction
by minimum integer class-balanced error; ties are deterministic.
Stump results and H1-only ablation are descriptive secondary comparisons.
The primary endpoint is weighted-plus-H1 minus weighted AP, not the
best post-hoc selected comparator. The paired family bootstrap uses 1000
draws, seed 3301, and the original locked minimum effect. Any degenerate
draw or insufficient families returns INCONCLUSIVE. The assumptions and
coverage limitations from Cycle 32 still apply. The feature design is
not an exhaustive graph or machine-learning baseline.

## Observed counterexample

The original synthetic square fixture has 20 training and 24 holdout
rows, with 12 declared holdout families. Its weak fixed thresholds miss
the difference in diagonal weights. Results:

| Model | Average precision |
| --- | ---: |
| Fixed conventional | 0.50 |
| Fixed conventional + H1 | 1.00 |
| Weighted conventional | 1.00 |
| Weighted conventional + H1 | 1.00 |
| H1 only | 1.00 |
| Weighted stump | 1.00 |
| Weighted + H1 stump | 1.00 |

Original incremental AP 0.50; strong-comparator incremental AP 0.00;
lower bootstrap percentile 0.00; all 1000 draws valid; CRITERION_NOT_MET.
Thus the earlier synthetic advantage does not survive this comparator.
It does not establish absence of topology benefit on other datasets.
A seeded matched negative control copies the same randomly selected
matrix into both opposite-label rows of each synthetic family; all seven
AP values are 0.50. This is a constructed no-signal control, not a
permutation p-value or an empirical type-I error estimate.

Freeze SHA-256 01ab1269daadce2d9e94afb6123971180a26d044041a8e53039b0c48b6bf7ecb.
Evaluation SHA-256 a69b565f2d2b19f467e8fefd83d977924a65f6e86a970e25e5f711952edfb32f.

## Verification and remaining limits

    python -m unittest discover -s tests -p test_tga_challenge.py -v

12/12 tests in the available retained source slice passed (6.154 s,
Python 3.13.5), including six existing Cycle 32 and six new Cycle 33
methods. New tests cover the counterexample, seeded matched negative
control, 30 vertex permutations, freeze tampering, delayed labels,
inconclusive criteria and actual CLI subprocesses.
Tested source/test Git blobs:
f61cf1e700bf98a4468c95b9a315f281e8371846
147c2ce556b4cd0f7fdbad6ddd96488828b9d43a.
The four existing core/persistence/prospective source/test files matched
their published hashes. The 129-test pinned profile and three external
acceptance tests were not rerun in this cycle. This adds six methods to
the prior recorded 138; not a 144-test consolidated pass.
One local end-to-end synthetic timing: prepare 0.024 s, evaluate 0.084 s,
not an isolated cost comparison. Shared feature extraction currently
computes persistence even for the conventional comparisons; independent
cost attribution, stronger general-purpose learners, statistical power
and actual prospective external data remain open. No release, evidence
promotion, trading, workflow, main or deployment authority changes.
