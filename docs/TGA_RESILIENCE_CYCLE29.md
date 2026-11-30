# Cycle 29 — Declared failure-domain resilience and improvement planning

Release HOLD. Exact finite resilience analysis over the existing projected
AND/OR evidence graph. Not a probability of failure or a causal model.

## Contract and reproduction

    python -m tools.tga_resilience request.json > resilience.json
    python -m tools.tga_resilience request.json --report resilience.json

Request fields: review (existing metadata/TECT review with resources null),
domains (mapping of every active projected premise and every proposed
improvement to a nonempty list of declared failure domain identifiers),
improvements (mapping of at most eight currently open projected premises
to positive integer scalar costs), failure_limit (1 or 2), budget, used,
reserve (nonnegative integer units, at most 10^9). For TECT, supply the same
trusted --root as the original review. Costs are assumed additive; reserve
sufficiency and actual acquisition success are not verified.

Recompute the baseline, enumerate all improvement subsets and all declared
domain failure subsets of size zero through failure_limit. Any failure
of a premise's listed domains makes it unavailable. Overlapping memberships
are allowed, so one failure can disable multiple otherwise alternative
routes. Improvements hypothetically make selected open premises available,
subject to the same failure rule. No evidence is promoted or changed.
Unselected open premises remain unavailable. This is a post-projection
scenario, not per-scenario native TECT dependency revalidation.

Report the baseline support by scenario, inclusion-minimal disruptive
domain sets within the failure horizon (null for a blocked baseline),
all plan costs, scenario failure counts and every least-cost plan that
survives all enumerated scenarios within budget minus used minus reserve.
If none exists, report NO_FEASIBLE_RESILIENT_PLAN. An already resilient
baseline admits the empty zero-cost plan. Counts are not probabilities or
estimates of reliability; the universe is caller declared, not inferred.
Unknown failure mechanisms are outside scope. Mandatory obligations
are never waived. Strict replay binds the report to the request and
rechecks local TECT artifacts. The existing request/report byte and graph
limits apply, plus eight domains and eight candidate premises, at most
37 failure scenarios, 256 plans and 9472 plan/scenario evaluations.
This is a standalone CLI, not integrated into the unified browser inspector.

## Observed synthetic results

Two active alternative premises A and B depend on Shared. D and E are
open alternative premises in Other, with costs 2 and 3. Available budget
after reserve is 3. Failure of Shared disables both original routes.
D is the unique minimum-cost plan for single-domain failure resilience.
If D and E both cost 2, both are reported as tied optima. Requiring
survival of both domains simultaneously is infeasible. Declared domains
do not establish independence.

Maximum-size fixture with eight proposed alternative premises each in
a distinct domain: all 256 plans and 37 scenarios evaluated. Surviving
two domain failures requires three premises; all 56 equal-cost optima
returned. This is an exact bounded result, not a scalability guarantee.

Local Python 3.13.5 retained source slice: 8/8 new tests passed (0.115s);
123/123 consolidated tests passed (13.996s); TECT self-test passed.
60 seeded route fixtures matched a separate direct route enumeration
reference for minimum cost and all tied plans. Tests cover shared and
overlapping failure domains, blocked/resilient baselines, budget/ties,
invalid input, strict replay, TECT artifact tampering and maximum
enumeration. Tested Git blobs:
90c5b0bc768d3f4fd2258f6271d14c3a5f24ec18
4f1b29b9588dd789314b3264ef15bf05ecd1eca6

Full GitHub clone still fails local DNS resolution. The existing Cycle 26
103-test pinned verifier is unchanged. Full repository/native checkout,
actual independence, empirical reliability, complete failure-domain
coverage and independent scientific validation remain open. No workflow,
trading, spending, deployment or evidence promotion changes.
