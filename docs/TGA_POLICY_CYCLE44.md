# Cycle 44 — Adaptive research policies and contingency optimization

Release HOLD. Exact finite minimax policies under declared static failure
scenarios and ideal observations. No live acquisition or probe capability.

## Interface

    python -m tools.tga_policy request.json --root TRUSTED_LOCAL_ROOT > report.json
    python -m tools.tga_policy request.json --root TRUSTED_LOCAL_ROOT --report report.json

Request fields: adversarial (exact Cycle 43 request), probes (map of
zero to four distinct IDs, different from candidate IDs; each record
contains premise and positive integer cost <=10^9). Probe premise
must be a reachable leaf in the declared domain mapping. Existing
TECT checks, input limits, hypothetical edge and evidence assumptions
apply. At most eight acquisition actions, four probes and 45 worlds.
All original graph edges remain fixed. Failure world is selected before
planning and does not change over the policy. No probabilities.

An acquisition attempts the selected candidate edge and its linked
premise at full cost even if withheld. Its ideal binary observation
is whether that premise is withheld in the world. A probe provides
the same ideal observation at its declared cost but adds neither
evidence nor an edge. Non-withheld does not mean currently supported:
only the Cycle 43 hypothetical acquisition semantics apply. Neither
a probe nor acquisition has actually occurred. Observation reliability,
timing, source authenticity and practical probe design remain open.

## Minimax policy

State = set of actions already attempted and set of scenarios consistent
with their observed results. Costs are additive, actions are one-use.
Stop only when every remaining scenario satisfies joint goal support
and zero H1 for the attempted acquisition subset (as evaluated by the
complete Cycle 43 table). Otherwise consider every unused action within
remaining budget and partition the scenario set by its declared outcome.
Minimize action cost plus maximum of child optimal costs; an action is
infeasible if any nonempty child is infeasible. A probe with constant
outcome is dominated by skipping it. The recursion terminates because
every action adds a bit to the used set. Induction on remaining actions
gives the exact optimum in this bounded model, including nonmonotone
geometry. Memoize states; ties use deterministic action order (sorted
acquisitions, then sorted probes). Return one optimum, not all tied trees.

Two searches compare acquisition-only observations with acquisition plus
probes. Check that feasible acquisition-only cost is no greater than
the feasible fixed plan, probe-enabled cost is no greater than
acquisition-only, and any feasible policy respects the perfect-
foreknowledge lower bound. Independently walk the returned tree in each
world and check terminal success against the baseline table, spent cost,
one-use actions and worst cost. This is an internal policy certificate,
not external certification of the baseline or real observations.
At most 100,000 memoized states per search; exceeding the limit aborts
instead of reporting infeasibility or an unverified optimum.
Input and compact report are bounded to 1 MiB; inherited baseline bounds
also apply. Strict replay rechecks local evidence and recomputes.

## Observed synthetic example

Cycle 43 square, goal G=(A AND B) OR C, A currently projected available,
C0 cost 2 linked to B, C1 cost 3 linked to C. Four worlds (no failure,
A, B, or C withheld). Add ideal ProbeC cost 1 revealing whether C is
withheld. Remaining budget 8.

| Strategy | Worst-case cost |
| --- | ---: |
| Perfect foreknowledge (lower bound) | 3 |
| Fixed robust plan | 5 |
| Acquisition-only adaptive policy | 5 |
| Probe-enabled adaptive policy | 4 |

Optimal policy: probe C; if withheld, attempt C0 (total 3); otherwise
attempt C1 (total 4). All four paths satisfy the modeled joint condition.
Worst-case saving vs fixed plan is 1 unit (20%). With remaining budget 4
no fixed plan is feasible but the probe-enabled policy is; with budget 3
neither is feasible. Simultaneous B and C withholding makes every policy
infeasible. These are hypothetical results conditional on perfectly
accurate observations and a static declared failure model, not actual
research cost savings. Nominal goal remains unsupported.
Report SHA256:
1ea7078c1b3c6989c9d83a341fcd089cba3188f5081de37ef121a3c6e6591928
Compact report 3507 bytes including newline. Acquisition-only search
visited 8 states, probe-enabled 18.

## Verification

    python -m unittest discover -s tests -p test_tga_policy.py -v

Python 3.13.5: six new methods passed (0.093 s); 78/78 retained
benchmark-slice methods passed (7.798 s); existing local TECT self-test
and actual CLI replay passed. 100 seeded small arbitrary finite games
(including nonmonotone success tables) matched an exhaustive un-memoized
set-based policy-tree reference. Tests include budget boundaries,
correlated impossibility, no-action cases, search-limit abort, input
validation, local artifact tamper rejection, nonmutation and strict replay.
New tested Git blobs:
dfc7a91bad1ffc3a0cafcd89bd2f30f1c0de1861
64c7eb185834a1064e3f89228644d5f8da8c28eb

The prior 129 pinned tests and three optional external acceptance
methods were not rerun. Full clone blocked by DNS; tested retained
source slice only. Standalone module, no unified platform or live
evidence integration. No independently verified acquisition or probe
model, observation errors, dynamic failure worlds, empirical utility
or external acceptance. No main, workflow, evidence promotion, spending,
trading, deployment or release authority changes.
