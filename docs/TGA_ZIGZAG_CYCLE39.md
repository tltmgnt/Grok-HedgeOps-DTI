# Cycle 39 — Finite intersection zigzag persistence

Release HOLD. This adds an actual finite type-A zigzag module over GF(2),
not merely a comparison of successive Betti numbers. No continuous-time,
causal, semantic or empirical validity claim.

## Contract and interpretation

    python -m tools.tga_zigzag request.json > report.json
    python -m tools.tga_zigzag request.json --report report.json

Request fields: vertices (1–8 fixed ordered unique identifiers),
threshold (integer filtration tick 0–1000), frames (1–8 snapshots, each
with at, known_at, matrix). Existing integer symmetric dissimilarity
validator and bounded JSON reader apply. Require strictly increasing
canonical UTC observations, known_at <= at, and fixed vertex count.
Vertex identity and availability are caller declarations. No timestamp
authentication. Threshold is fixed throughout this analysis.

At each observation form the flag complex of edges at or below threshold
(all vertices present). Insert the flag complex of the intersection of
consecutive edge sets. Flag complex commutes with this intersection.
The resulting diagram is K0 <- (K0 intersect K1) -> K1 <- ... .
Compute ordinary H0 and H1 on its 2-skeleta, with all maps induced by
inclusion. Bridge nodes are constructed from two observed snapshots,
not observations at intermediate times or online forecasts. The result
is retrospective and depends on the chosen intersection construction and
threshold; union or different intervening complexes can change intervals.
No time-duration or unique geometric cycle identity is inferred.
Interval endpoints are inclusive diagram-node indices, not filtration
birth/death ticks or clock timestamps.

## Algorithm and bounded certificate

Build deterministic cycle and boundary bases in common ambient chain
coordinates. Reduce inclusion images modulo target boundaries to express
maps in the target homology basis. For each contiguous node interval
compute the rank of the canonical map from the inverse limit (compatible
tuples) to the direct limit (direct sum modulo arrow relations). Compute
the kernel of compatibility constraints over GF(2), project to the
first node and take its span modulo the arrow relations. On a connected
type-A subdiagram the resulting rank counts interval summands containing
the entire subdiagram. Recover inclusive multiplicities by finite
differences r(i,j)-r(i-1,j)-r(i,j+1)+r(i-1,j+1), with out-of-range terms
zero. Reject negative multiplicities; reconstruct every computed rank
and check singleton dimensions. Return full homology-map columns as
integer bit vectors, dimensions, generalized rank table and intervals.
This reconstruction is an internal consistency check, not independent
certification of the rank calculation. Strict replay recomputes the
entire result; a digest alone does not authenticate evidence.

Eight snapshots yield at most 15 diagram nodes and 120 contiguous
subdiagram ranks per homology degree. One local eight-frame example
completed in 0.0064 s, not a scalability study or worst-case time bound.

## Synthetic distinction

Eight vertices, two disjoint squares; present edges weight 100, absent
edges 900, threshold 100. Snapshot sequence A,A (same square) gives H1
dimensions [1,1,1] and one interval [0,2]. Sequence A,B (distinct
squares) gives [1,0,1] and two singleton intervals [0,0], [2,2].
Both have identical snapshot H1 counts [1,1], but the modeled
intersection correspondence differs. A,A+B,B gives dimensions
[1,1,2,1,1] and intervals [0,2], [2,4]. Adding a diagonal to fill a
square in the middle snapshot yields [1,1,0,1,1] and intervals [0,1],
[3,4]. These are discrete zigzag interval summands, not proof that
physical or research features persist between observations.

Report SHA256:
same 04ec51ee0db7a26199bf182a307aaa7dc68cbc74a4238e8a7da20f49997e8d31
switch 6a1471534614e74e7e621944aec47a43f62fc67742fc53e93abf04e03f52e426
partial 39f51d484ee7a7613e995e4ee9557c85404e2213e9d512ea913e9c933b8485d9

## Observed verification

    python -m unittest discover -s tests -p test_tga_zigzag.py -v

Python 3.13.5: 6/6 new methods (0.116 s); 48/48 retained benchmark methods
(7.280 s). Separate actual CLI replay PASS. 100 seeded direct sums of
known interval modules with mixed arrow directions and invertible basis
changes recovered their authored interval multisets exactly (basis
conversion shares the GF(2) reducer, not an independent implementation).
30 random three-snapshot sequences checked both H0/H1 snapshot dimensions
against the existing persistence engine (180 comparisons). Handcrafted
continuity, split and fill cases, chronology and strict replay tested.
Sixteen existing benchmark-slice source/test blobs matched their earlier
published hashes. New tested blobs:
b7873eaf85078d1f524b9867140fedc2caed6a5a
1c83f45b83cb18b58fdecf4cf0c63766d5cf694d

Previous 129 pinned and three opt-in external acceptance tests were not
rerun. Independent zigzag-engine comparison, full repository regression,
multithreshold zigzag, union bridges, prospective validation and platform
integration remain open. No evidence promotion, spending, trading,
workflow, main, deployment or release authorization changes.
