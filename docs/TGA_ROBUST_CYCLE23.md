# Cycle 23 — Robust epistemic planning

Release HOLD. A standalone offline maximin sensitivity layer over Cycle 22.
Call tga_core.robust.analyze(models), mapping 1–8 scenario names to valid
Cycle 22 information models. Scenarios share all contract fields except
worlds, including observations, cost, budget, reserve, penalty and horizon.
Target categories must be interpreted consistently by the caller. An
observation impossible under any supplied scenario fails closed; the
operator must review the model set rather than silently drop a scenario.

Enumerate one shared deterministic first action and a shared second-action
choice (or stop) for every observable first outcome, at horizon two.
No policy may condition on unobserved scenario identity. At most four
reachable first-outcome categories across scenarios per available action.
Each branch obeys the common remaining budget. At most 8 * 8^4 + 1 policy
trees are considered. Maximize minimum scenario expected target entropy
reduction less cost penalty. Float tolerance 1e-12; ties favor lower maximum
scenario expected cost, then enumeration order; stop beats negligible or
negative gains. Report per-scenario values and individually optimized first
actions as diagnostics, not implementable clairvoyant strategies.
No scenario probabilities, calibration, arbitrary ambiguity sets, randomized
policies, time-consistency guarantee, or longer-horizon optimization.

Synthetic XOR: AB and BC target models share the first action B, then
choose A or C depending on the observed B. Each scenario gains 0.5 bits
in expectation and pays two units, yielding worst-case net 0.3 at penalty
0.1. The model-specific optima are 0.8, unattainable simultaneously by
a shared deterministic two-step policy. Adding AC gives no strictly
positive worst-case utility; stop. Increasing the two-model cost penalty
to 0.3 also stops. These are authored examples, not calibrated estimates.
Optional stopping does not waive mandatory evidence or review obligations;
reserve sufficiency and observation costs remain caller responsibilities.

## Observed verification

Python 3.13.5, retained source slice: six new tests passed (0.208 s);
85/85 consolidated tests passed (8.986 s), TECT self-test passed.
48 seeded weighted binary-outcome model sets at horizon one and two
matched exhaustive direct terminal-partition reference objective values.
An initial test incorrectly expected a positive three-model maximin score;
corrected to separate two-model gain and three-model stop fixtures.
Strict replay, invalid contracts, impossible observations, budget and
conditioning tested. Tested Git blobs:
6910f7d325c3377c6445957c7efbc1d319d7f743
334d22939dfd6505550dbbc09310017f51e5e53e

Run python -m unittest discover -s tests -p test_tga_robust.py -v.
Existing pinned verifier still covers original 59 tests. Full checkout
blocked by GitHub DNS. No full repository run, independent review,
external calibration, empirical effectiveness or actual native checkout
acceptance. No spending, execution, trading, release or deployment authority.
