# Cycle 25 — Declared evidence dependence and uncertainty sensitivity

Release HOLD. This standalone diagnostic extends Cycle 24 without changing
its original forecast reports. Call tga_core.dependence.analyze(model,
groups) with the existing validated calibration model and exactly one
declared cluster identifier per record. No automatic dependence detection,
authenticated grouping or independence inference is performed.

## Capped learning and evaluation

Compare ordinary Bayesian weights with a conservative sensitivity policy:
only the earliest available adjudication in each declared cluster updates
model weights (ties use record ID). Reuse Cycle 24 chronological evaluation
and likelihood updates; future and same-time labels cannot affect earlier
forecasts. This intentionally discards later labels for learning even when
they contain new information. It is not a fitted correlation model or
a universally conservative posterior. The grouping is retrospective unless
an external prospective protocol establishes otherwise.

For scoring, use resolved forecasts issued strictly before the first known
label in their own cluster; exclude later or simultaneous forecasts from
both methods and the fixed baseline to reduce repeat-label leakage.
Report excluded counts, cluster sizes, and equal-cluster mean Brier/log
loss for ordinary adaptive, capped adaptive, and fixed-prior predictions.
Unresolved outcomes are excluded. Equal-cluster weighting changes the
estimand from average row performance to average cluster performance.
Duplicate rows within a heterogeneous cluster can still change its score.

## Effective sample-size sensitivity

For n eligible rows with cluster sizes m_g, show
n_eff(rho) = n^2 / [n + rho sum_g m_g(m_g-1)]
at rho = 0, .25, .5, .75, 1. This concerns the unweighted row mean under
equal marginal variance, common exchangeable within-cluster correlation
and zero between-cluster correlation. It is not the ESS of the equal-cluster
scoring estimand or a measured independence count.

For at least ten evaluated clusters, use 1,000 deterministic paired
cluster resamples (seed 2501), comparing capped minus fixed cluster means
for Brier and log loss; report nearest-rank 2.5th and 97.5th percentiles.
Fewer than ten clusters yields INSUFFICIENT_CLUSTERS. The threshold is
a heuristic, not a guarantee of coverage. Intervals condition on already
computed forecast scores and assume exchangeable independent clusters;
they do not refit the sequential learner, account for cross-cluster
dependence from shared training history or establish frequentist coverage.
No inferential or empirical effectiveness claims are justified.

## Observed synthetic results

The Cycle 24 four-positive-label fixture assigned to a single cluster:
ordinary final model-A weight 256/257 (99.61%), capped weight 0.8
(80%), one learning update. Two resolved forecasts remain eligible for
scoring; two are excluded at/after the cluster's first known label.
The sensitivity at rho=1 gives effective_n=1 for these two eligible rows.
Adding an exact repeated observation under the same declared cluster
and a later-sorting ID leaves capped final weights unchanged. Singleton
clusters reproduce original final weights.

Reproduce:
    python -m unittest discover -s tests -p test_tga_dependence.py -v

Local retained source slice, Python 3.13.5: six new test methods passed;
97/97 consolidated tests passed in 8.942 seconds and the native TECT
self-test passed. Tests cover duplicate sensitivity, singleton equivalence,
unequal cluster sizes, unresolved and malformed inputs, strict replay and
a 12-cluster synthetic Brier reference with deterministic bootstrap.
Tested Git blobs:
fb296e1a7390bb09227b032b30be4158a88a4a56
2ad211991abb137676f62c87080fc74234408572

Full clone remains blocked by local GitHub DNS. The original Cycle 19
pinned verifier covers its original 59 tests; newer modules require
separate retained-slice/full candidate tests. Prospective grouping,
cross-cluster dependence modeling, interval coverage validation, empirical
calibration, independent reproduction and native checkout integration
remain outstanding. No promotion, spending, trading, deployment,
workflow or commercial gate changes; no release authority.
