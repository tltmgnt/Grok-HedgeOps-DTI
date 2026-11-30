# Cycle 45 — Uncertainty-aware robust research policies

Release HOLD. Bounded minimax planning under adversarial binary
observation errors, not a calibrated measurement-error model.

## Reproduce

    python -m tools.tga_uncertain request.json --root TRUSTED_LOCAL_ROOT > report.json
    python -m tools.tga_uncertain request.json --root TRUSTED_LOCAL_ROOT --report report.json
    python -m unittest discover -s tests -p test_tga_uncertain.py -v

Request is the Cycle 44 adversarial/probes contract plus error_limit
(integer 0–2). Recompute the TECT-checked Cycle 43 scenario/plan table.
Up to eight acquisition actions, four one-use probes, 45 static worlds.
Actual acquisition success and graph additions remain determined by the
true world and attempted acquisition subset, not by the reported
observation. Any binary observation, acquisition or probe, may be flipped.
The adversary may choose flips adaptively, subject to at most error_limit
total flips per realized path. No probabilities, changing worlds,
erasures, delays or unlimited correlated errors. Positive declared
costs, reserve and full charges for failed acquisitions remain in force.

## Exact bounded optimization

State comprises attempted action mask and disjoint bitsets of possible
worlds indexed by the number of observation mismatches so far. Given a
new reported outcome, keep worlds with matching true outcome in their
current layer; shift mismatching worlds one layer higher and discard
those exceeding the error limit. A fixed history uniquely determines
the mismatch count for each world. Stop only if the attempted acquisition
subset meets the joint condition in every remaining possible world.
Otherwise minimize the next action cost plus worst feasible child
continuation over all unused actions within budget. Any impossible child
makes the action infeasible. Induction on remaining actions establishes
the exact minimax recurrence in the declared finite model. Return one
deterministic optimum; sorted acquisitions then sorted probes break ties.

Recompute sensitivities for every error bound from zero to the requested
limit; compare the zero-error optimum with Cycle 44, check nondecreasing
cost/infeasibility and the fixed-plan upper and perfect-foreknowledge
lower bounds. Verify each true world and every permitted observation
path in the returned tree against the actual success table, one-use
actions, terminal costs and budget. This checks the internal model,
not the validity of real observations or scientific premises.
Each search has a 100,000 state ceiling; exceeding it aborts rather
than returning an unsupported optimum or infeasibility claim. Existing
baseline limits and 1 MiB input/compact-report bounds apply.

## Synthetic results

Cycle 44 square fixture with remaining budget 8 and one cost-1 probe:
| Error bound | Optimal worst cost | States evaluated |
| --- | ---: | ---: |
| 0 | 4 | 18 |
| 1 | 5 | 24 |
| 2 | 5 | 24 |

Fixed robust cost 5, perfect-foreknowledge lower bound 3. The 20%
ideal-probe saving disappears with one allowed incorrect observation.
At remaining budget 4, zero-error policy remains feasible but both
positive error bounds are infeasible. At error bound 2, returned policy
checks 16 terminal world/observation paths. Report 2208 bytes including
newline. SHA256 of report:
c91510fbd8248d7b48201a75e53b5d7868fca4d1bdddabd2459dd104e61c883d

Separate abstract two-world finite game: each world requires one of
two cost-10 acquisitions; three distinct cost-1 probes query the same
static fact, with the same global error budget. Optimal worst costs
11, 13, 20 for bounds 0, 1, 2 respectively, versus fixed cost 20.
This illustrates potential value of redundancy under a bounded error
assumption, not evidence that independent or reliable real probes exist.

## Verification and limitations

Six new methods passed (0.083 s); 84/84 retained benchmark methods
passed (9.177 s); actual CLI replay and existing TECT self-test passed.
100 seeded small arbitrary finite games matched exhaustive un-memoized
set-based decision-tree reference including nonmonotone success tables.
Tests cover cost sensitivity, budget, redundant probes, impossible
correlated scenario, state ceiling, empty action set, strict replay,
artifact tampering and input validation. All 31 retained pre-existing
source/test blobs matched the published candidate tree. New tested blobs:
f3d9ce46652088104fbe9a9001a924b15960cfad
bfd6735c7fdeee665bdec28dc49a9229e735bfa8

An intervening aggregate offline CI commit (8129cc55bd84164520e712007234bf6fbec74b62)
is preserved without workflow edits. Its aggregate checks are not claimed
passed on this revision. The prior 129 pinned and three optional external
methods were not rerun locally; retained slice only. Standalone module,
no live acquisition or integration into unified platform. No independent
verification of the error limit, actual cost savings, empirical
effectiveness, deployment or release authorization. No main, workflow,
evidence promotion, spending or trading changes.
