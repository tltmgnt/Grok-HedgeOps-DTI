# Cycle 40 — Finite time-scale zigzag grids and rectangular ranks

Release HOLD. This is a sampled multiparameter diagnostic, not a
complete multiparameter invariant, continuous-time homology or
empirical validation. Existing engines and earlier profiles unchanged.

## Contract

    python -m tools.tga_multiscale request.json > report.json
    python -m tools.tga_multiscale request.json --report report.json

Request has vertices (1–8 fixed ordered unique identifiers), thresholds
(1–4 strictly increasing integer weights in [0,1000]), frames (1–8
complete matrix observations with at, known_at, matrix). Same bounded
strict reader, matrix and chronology contract as Cycle 39. IDs,
timestamps and matrix construction remain unauthenticated declarations.
Use an externally retained request digest and trusted reviewed code for
replay. Reports must fit the reader's 1 MiB bound.

At every selected threshold build the intersection zigzag of flag
complexes on the fixed vertex set. Vertical arrows are inclusions at
successive thresholds, horizontal arrows from intersection bridges to
adjacent snapshots. The entire diagram is retrospective: a bridge is
not an observation between dates. Compute H0/H1 bases and induced maps
over GF(2), and compare both compositions in every elementary square
on all source basis vectors. Return maps (integer bit-vector columns)
and dimensions for each degree. A failure in commutativity rejects
the report.

## Rectangular generalized ranks

For each nonempty contiguous time-node interval [i,j] and scale-index
interval [a,b], compute rank of the canonical limit-to-colimit map
on the corresponding connected subdiagram. Reuse the Cycle 39 GF(2)
compatibility-kernel/arrow-relation routine with local row-major node
indices; that routine operates on connected diagrams, not just paths.
The output rows are [a,b,i,j,rank]. All indices are inclusive and zero
based; scale indices refer to the selected thresholds, not raw ticks.
Ranks are checked for monotonicity under enlargement of a rectangle
and equality to singleton dimensions. In a single-scale slice, recover
the type-A intervals by finite differences and reconstruct all its
ranks. Do NOT invert rectangular ranks to claim a global rectangle
decomposition: general grid modules need not decompose into rectangles.
Neither rectangular ranks nor the slice barcodes are claimed to classify
arbitrary grid modules. Rank counts do not identify a unique geometric
cycle. A positive rank reports compatible homology information surviving
the specified modeled diagram, not a research gap or causal mechanism.

## Observed examples

Eight vertices, two disjoint squares; edges weight 100 and nonedges 900.
Thresholds 0,100,500,900. For two snapshots with the same square,
H1 dimensions (rows=scale, columns=snapshot/bridge/snapshot) are
[0,0,0], [1,1,1], [1,1,1], [0,0,0].
The rectangle spanning both snapshots and scales 100–500 has rank 1;
enlarging through scale 900 makes rank 0. Switching to a disjoint
square at the second snapshot instead yields [1,0,1] at scales
100 and 500, hence rank 0 on the 100–500 time-spanning rectangle.
Equal H1 snapshot dimensions do not imply correspondence.

The maximum configured grid is 4 scales x 15 time nodes = 60 nodes,
1200 nonempty contiguous rectangles per degree, 42 elementary squares
per degree. An alternating-square eight-frame fixture produced 2400
rank values and 84 commuting-square checks in approximately 0.242 s
locally; its formatted packet was 301636 bytes and CLI replay passed.
One timing is not a scalability or worst-case guarantee.

Report SHA256:
same 6b5a098938d4f60cac6cee312c848ca851bcf411bf4f65211c7bdb1362913234
switch a63213a9199198896875deb14920fb0decfae0942e4f5c478d5860127cddc900
max 168111190a12ea44c445c61a518c8a030d3f6ebb160fd8b048ad699f349fd74d

## Verification and open gates

    python -m unittest discover -s tests -p test_tga_multiscale.py -v

Python 3.13.5: 6/6 new methods passed (0.707 s); 54/54 retained
benchmark-slice methods passed (7.621 s). 20 seeded three-frame cases
compared 160 degree/scale slices (all ranks, dimensions and intervals)
against Cycle 39. Another 20 three-frame cases compared 1200
single-snapshot cross-scale ranks against ordinary persistent barcodes.
50 seeded direct sums of known rectangle modules gave 4500
rectangle-rank comparisons against authored support-containment counts.
These references share existing mathematical primitives or use
constructed modules; no independent multiparameter implementation
certification. Negative commutation test, strict replay and maximum
grid/chronology/input bounds tested. New tested Git blobs:
8741269e0adc86f5ee451ee862b62f605d99358b
43433e1874fc7acc6191403e9009c6a416037b55

Previous 129 pinned tests and three optional external tests were not
rerun. The new module is standalone, not integrated into the unified
platform. Full repository/native acceptance, independent algebraic
verification, threshold sensitivity on actual research networks and
prospective effectiveness remain open. No workflow, main, evidence
promotion, trading, spending, deployment or release authority changes.
