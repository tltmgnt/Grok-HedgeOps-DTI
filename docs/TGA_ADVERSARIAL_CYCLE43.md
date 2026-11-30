# Cycle 43 — Adversarial evidence and robust joint intervention planning

Release HOLD. This is exact finite optimization over declared hypothetical
failures and edge additions, not an empirical risk model or permission to
acquire evidence, change claims, spend resources or execute trades.

## Interface and scenario contract

    python -m tools.tga_adversarial request.json --root TRUSTED_LOCAL_ROOT > report.json
    python -m tools.tga_adversarial request.json --root TRUSTED_LOCAL_ROOT --report report.json

Request fields:
- review: exact Cycle 42 obligation request. The actual local TECT
  checker and provenance adapter run once for the baseline; their errors
  abort analysis. Existing artifact, root, time, scope and version
  limitations apply.
- domains: exact coverage of every reachable leaf of the projected goal
  (including currently unavailable and never-evidenced leaves). Each
  premise has a nonempty list of unique domain IDs, at most eight distinct
  domains across the request. Any failed member domain disables that
  premise. If an existing declared lineage group contains multiple
  reachable premises, require a common domain for those members. This
  conservatively preserves the shared lineage in the scenario model; it
  neither establishes actual source dependence nor independence.
- failure_limit: integer 0–2. Enumerate all domain subsets up to that
  cardinality, including the empty set.
- stress: map of at most eight additional named, nonempty, unique-leaf
  withholding lists. Each is a standalone scenario, not combined with
  domain subsets or other stress lists.

The scenario order is deterministic: domain combinations by size then
lexicographic order, followed by named stresses in sorted order. Reports
reference scenarios by zero-based index. Scenario zero is no failure.
Named adverse cases are withholding scenarios, not new evidence records,
scientific contradictions, probabilities or calibrated loss estimates.

## Conditional robust objective

Let A be the currently available reachable premises under the real
evidence projection, P(S) the premises declared for selected candidate
edges S, and W the withheld premises. For a scenario the temporary
availability set is (A union P(S)) minus W. Recompute the authored
AND/OR goal. A selected candidate edge survives only if its linked
premise is in this set. All ORIGINAL graph edges remain fixed, even
if their scientific interpretation might depend on failed evidence.
The model does not supply those original-edge bindings. Reuse the
previous complete subset geometry table for the surviving edge set.
Do not assume that losing an edge necessarily increases H1.
Every plan pays its full declared cost even when acquisitions fail.
No spending approval or prospective evidence validation.

For each plan retain separate semantic failure indices, geometric failure
indices, their union, and worst target H1 dimension. Verify the empty-loss
case against the baseline. Report all minimum-cost feasible fixed plans
that satisfy the hypothetical goal and zero H1 in every declared scenario;
null cost and empty plans if none. As in Cycle 42, zero H1 is a caller's
toy target, not a measure of scientific quality. Distinct scenarios that
produce identical withholding sets remain separate. No failure probabilities
or independent draws are assumed.

Also return each scenario's minimum-cost feasible plan(s), computed as
if the failure were known before selecting the plan, and the maximum of
those minima (null if any scenario infeasible). This is a perfect-
foreknowledge lower bound on a robust fixed plan's cost, not an implementable
adaptive acquisition policy or evidence that failures can be observed.
Strict replay recomputes the baseline and the full analysis, using the
supplied trusted artifact root. Compact report JSON and input are each
limited to 1 MiB, including earlier baseline size restrictions.

## Synthetic counterexample

Reuse the Cycle 42 square: goal G=(A AND B) OR C, A currently available,
candidate C0 (cost 2, premise B), C1 (cost 3, premise C); budget 10,
used 1, reserve 1. With one domain per premise and up to one failed domain:

- No loss: cheapest joint plan C0, cost 2.
- Failure A or B: C1 is feasible, cost 3.
- Failure C: C0 is feasible, cost 2.
- All four scenarios: C0+C1, cost 5, is the cheapest fixed robust plan.
- Perfect-foreknowledge worst cost is 3, not an achievable policy.
- At remaining budget 3, every scenario has its own feasible plan, but
  no fixed robust plan exists.
- Simultaneous withholding B and C, whether via shared domain or named
  stress, blocks every joint plan. Actual revocation of A moves the
  nominal optimum to C1 and makes single-domain robustness infeasible.

Current goal unsupported throughout the baseline example; no obligation
completion. Synthetic nominal report SHA256:
56440741a652de5dd41e7cdaaeef783444a5e0b4acef5125bdd199b27d3ba45c

## Observed verification

    python -m unittest discover -s tests -p test_tga_adversarial.py -v

Python 3.13.5: six new methods passed (0.280 s); 72/72 retained
benchmark-slice methods passed (8.010 s); existing local TECT self-test
and separate CLI replay passed. Forty seeded fixtures (544 plan-scenario
evaluations) checked semantic outcomes against direct DNF evaluation,
geometry against the ordinary persistence engine on explicitly rebuilt
matrices, and robust optima against direct enumeration. Tests also cover
shared-lineage rejection, stress and revocation, budget and perfect-
foreknowledge distinction, malformed inputs, nonmutation, replay
tampering and local artifact digest failure. Internal reference, not
independent mathematical certification.

Separate maximum configured fixture: eight candidates, eight domains,
two-domain loss limit and eight named stresses; 256 plans x 45 scenarios
= 11,520 evaluations. Compact packet 84,048 bytes (excluding newline).
Maximum-fixture report SHA256:
4745d27f92967964bf92ae810b1672aa7c239660801466f9a54138f535e14c3c
No general worst-case runtime guarantee.

Tested new Git blobs:
c40e5da4a940b78399e8337d6a19c44ed6fee05b
d56667f2f0a050ab85d5039277060829901f2cc5

Twenty-seven retained pre-existing source/test blobs matched the preceding
published candidate. The previous 129 pinned and three optional external
tests were not rerun. GitHub full clone still fails DNS in the local
environment. Standalone module, not unified platform integration. Current
evidence is checked locally; future acquisitions and simultaneous failures
are explicit assumptions, not a future TECT validation simulation.
Independent acceptance, original-edge evidence dependency mapping,
sequential recourse planning, and prospective effectiveness remain open.
No workflow, main, evidence promotion, spending, trading, deployment
or release authorization changes.
