# Cycle 24 — Chronological calibration and Bayesian model weighting

Release HOLD. This is a bounded descriptive and prequential evaluation
module, not a trained real-world model or a promotion policy.

Call tga_core.calibration.analyze(model) with schema tga-calibration/1,
scope (identifier), asof (timezone-aware timestamp), priors (positive
integer weights for 1–8 named models), bins (integer 1–20), and records
(1–512 unique forecast IDs). Each record has id, forecast_at,
probabilities_ppm (one integer 1..999999 per model), outcome (0,1 or null),
and known_at (null for unresolved records). All forecasts must be at or
before asof. Resolved labels must be known strictly after their own
forecast and no later than asof. Exact 0/1 probabilities are rejected
rather than silently clipped. Duplicate IDs are rejected.

The fixed baseline mixes forecasts using the original prior weights.
The adaptive mixture uses log-space Bayesian likelihood updates on
labels known strictly before each prediction. Same-time labels cannot
affect the prediction. Final posterior weights include all labels known
by asof. This is conditional on the supplied forecast streams and valid
sequential likelihood factorization; correlated labels, duplicated
underlying events, selective adjudication, unreliable timestamps and
retrospectively authored forecasts can invalidate the interpretation.
Unique IDs do not establish independence. No automatic integration
with robust research policies, evidence promotion or trading decisions.

Reuse pea_assurance.calibration for binary Brier score, equal-width
expected calibration error and reliability bins. Add mean logarithmic
loss in nats; all scores use the identical resolved subset. Unresolved
counts are reported and never imputed; no resolved labels yields
undefined scores. ECE is bin-dependent, not proof of calibration.
No confidence intervals, recalibration fitting, independently blinded
labels, model validity or held-out empirical benefit established.

Synthetic fixture: two equally weighted models predict 0.8 and 0.2
for four subsequently positive labels; a fifth prediction is unresolved.
Strict availability counts at the five forecasts are 0,0,0,1,4.
The adaptive forecasts for the four resolved items are 0.5,0.5,0.5,0.68.
Brier: fixed mixture 0.25, adaptive 0.2131, model A 0.04, model B 0.64.
The final model-A weight is 256/257 under the assumed likelihoods.
These deliberately chosen outcomes illustrate mechanics, not empirical
learning effectiveness or calibrated posterior confidence.

## Reproduction

    python -m unittest discover -s tests -p test_tga_calibration.py -v

Observed local retained slice: six new tests passed (0.017s), 91/91
consolidated tests passed (8.539s), native TECT self-test passed.
60 seeded weighted-model fixtures (300 forecasts) compared adaptive
predictions with a separate exact Fraction calculation. Also tested
delayed and same-time labels, unresolved labels, score values, invalid
inputs and strict replay. Native PEA source hashes matched Git:
ea285edd5027ca97962230b9995233da464fad51 (init),
a707f3e4a9ceaf07fea7d40d7b3d56490726cdb3 (measurement).
New tested source/test blobs:
59a0c8b19d1d201bc45a3ba2d781439b6d1ad1f3
6e86480c0793552ef1a09ca0b24d54a7d396f91a.

Full clone remains blocked by local GitHub DNS. The original Cycle 19
pinned verifier covers its original 59 tests, not this module. Full
native checkout, independent reproduction, authenticated prospective
forecast and label records, empirical calibration, uncertainty intervals
and release qualification remain open. No workflow, spending, promotion,
trading or deployment authority changes.
