# Cycle 12 — Higher-order structural recovery benchmark

Offline finite authored relations, no execution authority. This implements the
projection hierarchy in docs/mra-x-tga/README.md. It is not a homology invariant,
a general constraint solver, or a discovery algorithm for unknown constraints.

## Model and benchmark

Use tga_core.structural.analyze(model) with schema tga-structural/1, domains
(a mapping from variable name to positive domain size, values 0..size-1), and
constraints (a list of scope/allowed records). Each scope is a nonempty list
of distinct variables; allowed is a list of distinct tuples in that scope's
order. An empty allowed relation is infeasible. An empty constraint list is
unconstrained. Bounds: 1–7 variables, domain sizes 1–16, at most 1024 global
assignments, 32 constraints and 1024 allowed tuples per relation.

F is the set satisfying all authored relations. At order k, R_k is the
intersection of inverse projections of F on all k-variable scopes. L_k is the
set satisfying the original relations with arity at most k. For each k,
F is contained in R_k, which is contained in L_k. Both equal F at full order.
Report the cardinalities, gaps, first exact orders, and for each excluded
assignment a deterministic minimum-order scope witness absent from the
corresponding projection of F. The report binds the supplied model and has
deterministic replay. A witness is not an independently established unsat
certificate: the projections depend on exhaustive enumeration of F.

The exact projection oracle is intentionally privileged. Do not compare its
runtime or apparent recovery effectiveness against a solver without accounting
for that access. The arity-only baseline also ignores higher-arity constraints;
it is not representative of all CSP solvers. No performance superiority claim.

## Synthetic examples

Even parity on n binary variables: for 1 <= k < n, all 2^n assignments survive,
and the gap is 2^(n-1). At n, the gap vanishes. For 3 variables the gap is
4, 4, 0. A=B and B=C has 2 feasible assignments and minimum exact order 2.
Adding A!=C gives an empty F: the privileged oracle sees infeasibility at
order 1, while the arity baseline detects it at order 2. This illustrates why
oracle access must not be confused with efficient structural recovery.

## Validation

Run python -m unittest discover -s tests -p test_tga_structural.py -v.

Six isolated test methods passed, including 60 seeded small models compared
with direct exhaustive reference calculations, parity dimensions 2–7, empty
and multivalued cases, minimum-order exclusion witnesses, replay and invalid
input rejection. Local test run used only the new standalone module and tests.
Full repository, prior-cycle integration, independent reproduction and
application to market data remain unverified. No workflow, API, dependency,
trading permission or commercial gate changes.
