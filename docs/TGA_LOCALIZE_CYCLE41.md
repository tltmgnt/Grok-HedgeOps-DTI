# Cycle 41 — Fixed-threshold obstruction localization and repair sensitivity

Release HOLD. An H1 class is a mathematical obstruction to filling a
cycle with triangle boundaries in a chosen flag complex. It is not in
itself a missing scientific fact or proof that research should close a gap.
A zero H1 dimension is a caller-chosen toy optimization objective, not a
general research-quality metric. Closing a mathematically meaningful loop
can destroy useful information. No actual evidence or obligation changes.

## Contract and reproduction

    python -m tools.tga_localize request.json > report.json
    python -m tools.tga_localize request.json --report report.json

Request contains vertices (1–8 unique ordered IDs), matrix (existing
bounded symmetric integer dissimilarity contract), threshold (integer
0–1000), candidates (0–8 unique absent edges), budget, used, reserve
(integer 0–10^9, budget minus used minus reserve nonnegative). Each
candidate has id, edge (two vertex IDs), cost (positive integer <=10^9)
and obligation (caller-declared review-obligation ID). Costs assumed
additive; no shared-cost or dependency constraints. Obligation IDs
are only labels, not bound to a native evidence register, and may repeat.
Edges at or below the fixed threshold form the flag complex. A selected
candidate hypothetically adds its edge and all induced flag triangles;
no modification of input matrix, or evidence assertion, is performed.
No deletion, multi-threshold intervention or causal counterfactual claim.

## Mathematics and optimization

Reuse Cycle 39 GF(2) homology bases and induced inclusion maps.
Report deterministic baseline basis representative 1-chains as vertex
pairs; these are noncanonical, not shortest cycles, and may contain
more than one connected component. For each subset of candidates
(at most 256, including empty), compute inclusion f:H1(K)->H1(K')
and report rank f, dim ker f = dim H1(K)-rank f, and dim coker f =
dim H1(K')-rank f. These dimensions distinguish loss of original
homology information from newly generated homology information;
they do not identify unique physical cycles. In particular, edge
addition may create new H1 classes. Enumerate all subsets regardless
of feasibility, mark budget feasibility and return every minimum-cost
feasible subset with target H1=0. If baseline H1=0, the empty plan
is optimal; if none meets the target report NO_FEASIBLE_ZERO_H1_PLAN.
No claim of a global optimum outside the declared candidate universe.

For the deterministic first tied optimum, use labeled triangle
boundary reduction to express each original basis chain as a sum of
present triangle boundaries in the hypothetical target. Return triangle
lists and declared obligation labels for human review. Certificates
show the original classes are filled under the modeled intervention;
zero final dimension is separately computed. Strict replay recomputes
the whole report. The other tied plans are listed without separate
triangle certificates. No shortest filling, external evidence
authentication, obligation completion or spending approval.

## Synthetic examples and verification

Square at threshold 100 (side weights 100, diagonals 900).
Add diagonal V0-V2 for cost 2 or V1-V3 for cost 3, available budget
8 after used/reserve. Both individually remove the original class;
unique cheapest plan C0, cost 2. Two triangles V0,V1,V2 and V0,V2,V3
sum over GF(2) to the original square boundary. On a four-vertex
path, adding the endpoint edge instead creates H1=1; adding an edge
is not automatically a repair. Equal cost diagonal candidates return
both optima; reserve can make all nonempty plans infeasible.

Synthetic report SHA256:
9c7349fd202fcddf70ebb65f204c0204a634c4533bf4e544eb29ebaf866ba2a0

    python -m unittest discover -s tests -p test_tga_localize.py -v

Python 3.13.5: six new methods passed; retained benchmark suite
60/60 passed (7.599 seconds). CLI replay PASS. Forty seeded six-vertex
fixtures with four candidate edges each yielded 640 plans; original
engine persistence at levels 100 and 200 independently checked target
H1 dimension and inclusion image rank (original edges enter at 100,
selected candidates at 200), plus all minimum-cost ties. This reference
uses an existing internal engine, not independent external certification.
Explicit XOR filling check, new-cycle counterexample, budget and ties,
256-plan maximum, malformed candidates, nonmutation and strict replay
tested. New tested Git blobs:
e8645100130eb5296238d4d747163c7be9d110f5
13ce58fb79c4d52a0c63f9eeb6a6ec2153d676e9

Earlier 129 pinned tests and three optional external tests were not
rerun. Retained source slice only; full repository/native acceptance
and empirical validation remain open. New standalone module not
integrated into unified platform, TECT or semantic evidence review.
No main, workflow, evidence promotion, spending, trading, deployment
or release authority changes.
