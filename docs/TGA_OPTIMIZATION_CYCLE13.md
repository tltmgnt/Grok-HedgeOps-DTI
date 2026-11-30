# Cycle 13 — Research energy optimization

Offline, advisory resource planning over authored completion routes. This is
not a scheduling service, an information-gain estimator or authority to spend.

## Contract

Use tga_core.optimization.plan(routes, tasks, mandatory, budget, used, reserve).
Routes are lists of task IDs; mandatory is a list of additional required IDs.
Every candidate includes all mandatory tasks exactly once. The caller must
supply the complete mandatory set; the planner does not discover governance
requirements or waive any existing gate. The tasks mapping provides estimates
for exactly the union of all route and mandatory IDs. Each estimate and each
budget vector contains cost_microunits (in one consistent caller-defined
currency), minutes (sequential elapsed-time estimate), and calls. All are
nonnegative bounded integers. Used and reserved resources reduce the remaining
budget; an already-exceeded budget fails closed.

The planner enumerates the distinct augmented routes, reports resource excess
and computes the exact nondominated feasible frontier under the supplied
additive estimates. Equal vectors retain all distinct tied routes. Shared
tasks within a route count once. The task review ordering is a deterministic
heuristic: mandatory first, then descending frontier and feasible route
coverage, then ascending resource estimates and identifier. It is not an
optimal execution sequence, expected information gain, or claim of efficiency.
If no feasible route remains, the status is NO_FEASIBLE_PLAN. There is no
spending, execution or promotion authority.

Example: A costs 2 and takes 8 minutes, B costs 8 and takes 2 minutes, C costs
9 and takes 9 minutes. Required review R adds 1 cost unit and 1 minute. With
10 units and 10 minutes remaining, A+R and B+R are nondominated; C+R is
dominated. Tightening either budget changes the feasible candidates without
removing the review. Values are synthetic.

The plan_native adapter recomputes the native MathOS completion sets through
Cycle 9 and requires the finite oracle PASS before planning. That integration
has not been run. Direct plan calls trust caller-authored routes and cannot
establish completeness or proof validity. replay recomputes direct plans and
compares all fields. No new dependencies or runtime modifications.

## Verification

Run python -m unittest discover -s tests -p test_tga_optimization.py -v.

Six isolated tests passed (80 seeded comparisons to a separate reference
calculation, mandatory tasks, reserve accounting, empty completion route,
tamper detection, invalid input). Source and test files were tested in an
isolated standard-library package. Full repository and native integration
tests remain pending; the local runner could not resolve github.com.

Limits: 256 routes, 64 distinct tasks, three resource dimensions and integer
estimates up to 10^12. Estimates are not actual measurements, probabilities,
or independently validated bounds. Parallel work, task prerequisites,
uncertainty, rework, and adaptive information acquisition are not modeled.
No workflow, permissions, broker, commercial gate or spending changes.
