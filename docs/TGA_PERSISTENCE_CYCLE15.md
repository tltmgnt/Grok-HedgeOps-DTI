# Cycle 15 — Bounded persistent homology

Experimental offline reference module. This adds genuine finite H0 and H1
persistence over F2 for an explicit integer-weight flag filtration. It does
not equate a homological feature with a missing proof, unreliable evidence,
a causal relationship or a trading signal.

Use tga_core.persistence.analyze(matrix) with a symmetric square integer
dissimilarity matrix, zero diagonal, weights 0..1000, 1–16 vertices, and
at most 32 distinct levels. Triangle inequality and positive separation
are not required. Vertices enter at zero, edges at their weight and triangles
at the maximum of their three edge weights. If the input is a metric this
is the 2-skeleton of its Vietoris–Rips filtration. Only dimensions 0 and 1
are reported. All edges and triangles eventually enter, so the terminal
complex has one H0 class and no H1 classes. Zero-length pairs are counted
separately and excluded from the barcode. Death=None denotes essential bars.

Standard boundary-column reduction computes the bars. A separate rank
calculation checks the ranks of H0 and H1 inclusion maps for every ordered
pair of filtration levels s <= t, not merely the Betti numbers. All vertices
are present throughout, so the H0 rank equals the number of components at t.
For H1 the rank is dim Z1(s) minus dim(B1(t) intersect C1(s)); the latter
intersection dimension is the rank of the triangle boundaries at t minus
the rank of their projection onto edges outside C1(s). Compare these ranks
with the number of barcode intervals born at or before s and dying after t.
Mismatch aborts without a result. Input/report digests support exact replay,
not origin authentication. This is an algorithmically separate rank check,
not external independent validation.

Synthetic square: four side distances 1, two diagonal distances 2.
H0 has three bars [0,1) and one essential bar. H1 has a single bar [1,2).
A filled triangle has no positive-length H1 bar. Two disconnected squares
with inter-square distance 3 have two bars [1,2).

Validation: python -m unittest discover -s tests -p test_tga_persistence.py -v.
Six isolated tests passed (0.024 seconds observed), including 60 seeded
filtrations with rank checks, 16-vertex/696-simplex boundary, permutations,
tied weights, a fixed filtration shift, tampering and invalid input.
The shift fixture is not a general stability benchmark. Full repository
integration, comparison with an external persistent homology library,
general perturbation studies, and empirical news/market validation remain
pending. Existing news_topology.py and workflows are unchanged. No new
dependencies, external calls, authority, or commercial gate changes.
