# Cycle 22 — Bounded adaptive information-gain planning

Release HOLD. New standalone advisory module, not a provider, scheduler, or
execution policy. The model is a caller-authored finite joint distribution
over possible target categories and potential observations. Positive integer
world weights are normalized conditional on observations already supplied.
Each action has a fixed positive integer cost, at most four possible outcomes,
and can be selected at most once on any path. Dependence is represented
explicitly, not by assuming independent sources.

## Model and objective

Call tga_core.information.analyze(model) with schema tga-information/1,
worlds (weight, target, outcomes), actions (name to cost), observations
(name to outcome), budget, used, reserve, penalty_millibits_per_unit and
horizon (1 or 2). At most 64 worlds, eight actions, eight target categories,
four outcomes per action, and nonnegative integer budget fields up to 10^6.
Costs and world weights must be positive. Impossible observations and
overspent budget including reserve are errors. Used cost is caller supplied,
not independently reconciled against observations. Reserve is caller
supplied for mandatory work or other obligations; this planner cannot verify
its sufficiency. Existing mandatory reviews must remain in force.

Enumerate available first actions and, conditionally on each possible
outcome, available second actions or STOP. Maximize expected target entropy
reduction minus penalty times expected cost, subject to the remaining budget
on every branch. Shannon entropy uses base-two logarithms; arithmetic is
floating point with a 1e-12 comparison tolerance. Equal scores prefer lower
expected cost, then earlier sorted action. STOP wins when improvement is
not greater than the tolerance. STOP means optional research only, never
waiving a required review or certifying a claim. No action is executed.
Reports are fingerprinted and replayed with strict type comparison.
Replay is local deterministic verification, not authentication.

## Synthetic XOR demonstration

Four equally weighted worlds, binary A and B, target XOR(A,B). Copy observes
the same outcome as A. Budget 3 cost units, reserve 1, penalty 0.1 bits per
unit. One-step information gain is zero for each action, so horizon one
stops. Horizon two chooses A then B on both branches, obtains one expected
bit, costs two units and has net objective 0.8 bits. After A is observed,
Copy gives zero conditional information. Reserve 2 or penalty 0.6 bits
per unit causes optional stopping. These probabilities are illustrative,
not estimates learned from evidence or financial data.

## Verification

Run python -m unittest discover -s tests -p test_tga_information.py -v.
Local Python 3.13.5 retained source slice: 6/6 new tests passed (0.017 s);
79/79 consolidated tests passed (9.685 s), native TECT self-test passed.
60 seeded weighted models compared one-step gain with a separately
formulated joint/marginal mutual-information sum. Two-step XOR and budget
fixtures, conditioning, invalid inputs and strict replay were checked.
No general two-step independent exhaustive oracle or probability calibration
was performed. Tested source/test Git blobs:
c47f339eff6b5a99dff5ae2cd1874482f7dd872d
2bd09540efa7ee11e45a5a4f28bd4f3ba95775b1.

The existing pinned Cycle 19 verifier covers its original 59 tests, not this
new module. Full clone remains blocked by local GitHub DNS. Integration with
the unified CLI, evidence topology, empirical calibration, richer uncertainty
models, independent review and full native checkout acceptance remain open.
No empirical effectiveness, spending, evidence promotion, trading, release
or deployment authority is established. No workflows or main files changed.
