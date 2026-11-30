# Cycle 36 — Adaptive filtration coarsening and certified count bounds

Release HOLD. Finite mathematical diagnostics only. The existing persistence
engine, unified platform and earlier verification profiles are unchanged.

## Contract

    python -m tools.tga_multiresolution request.json > report.json
    python -m tools.tga_multiresolution request.json --report report.json

Request keys: matrix (existing symmetric integer dissimilarities, 1–16
vertices, at most 32 distinct weights including zero), max_error_ticks
(integer 0–1000), target_levels (integer 1–32), long_duration_ticks
(integer 0–1000), resolve_count (Boolean). Input uses the existing bounded
strict JSON reader. The level target is soft, NOT a hard runtime or memory
budget. Original engine bounds still apply, even when coarsening might
otherwise make a larger input tractable.

For radius e, map all weights <= e to mandatory center zero. Cover the
remaining sorted weights greedily: start with the smallest uncovered w,
include all weights through w+2e, use the integer midpoint of the first
and last covered weight. This minimizes the number of centers for that
radius: zero cannot cover a weight >e, and any interval covering the first
uncovered weight can reach no farther than w+2e. Applying this argument
successively proves the cover optimum. Binary search finds the smallest
integer radius meeting the level target, or the smallest radius attaining
the minimum possible level count under the cap when the target is
unattainable. Deterministic mapping need not preserve strict weight
ordering (ties can merge). Diagonal remains zero. Distinct positive
weights may map to zero. No triangle inequality assumed.

## Stability and task-specific count certificate

Let epsilon be the actual maximum absolute weight change. Each simplex
filtration value is a maximum of edge weights (vertices at zero), so it
changes by at most epsilon. The two finite flag filtrations on the same
vertex set are epsilon-interleaved by inclusions in both directions.
For their pointwise finite-dimensional persistence modules over F2,
the standard algebraic stability theorem yields bottleneck distance
at most epsilon in H0 and H1. This is a theoretical upper bound, not
a computed exact bottleneck distance. The existing engine separately
rank-checks the coarsened H0/H1 intervals. Zero-length pairings are not
covered by the claimed barcode preservation.

For original positive/essential H1 intervals with lifetime strictly
greater than T: count coarsened finite intervals with lifetime >T+2epsilon
plus essential intervals for the lower bound. If T>=2epsilon, count
coarsened finite intervals with lifetime >T-2epsilon plus essential
intervals for the upper bound. Otherwise upper is null (unresolved).
Indeed matched finite lifetimes differ by at most 2epsilon, and
unmatched intervals have lifetime <=2epsilon. Essential intervals
must match essential intervals. Agreement certifies the exact requested
count, not all interval endpoints. If resolve_count is true and the
bounds disagree, run the exact original engine and return its count,
retaining the attempted mapping and report digest. Report final target
attainment honestly; the fallback may exceed the soft level target.
No hidden original persistence call in the approximation-only path.

## Observed synthetic results

Cycle 35 corpus (62 matrices). Parameters: max error 150, target 3
levels, lifetime threshold 400, resolve_count false. Total original
levels 291; total coarsened levels 184. All 62 met the level target;
30/62 gave an exact long-H1 count, 32/62 remained unresolved. Maximum
actual error bound 150 ticks. Five sequential batch runs, median
exact engine 28.05 ms versus approximation wrapper 31.09 ms (local
Python 3.13.5). Includes mapping, packet construction and rank checks,
different outputs; not an isolated algorithm comparison. Fewer levels
reduce the number of rank-check level pairs but do not reduce the
underlying simplex count. No speedup or resource guarantee established.

Square witness with sides 100, diagonals 900, target 2, cap 100,
threshold 400: exact [100,900), approximate [0,900). Count certified
as one without exact fallback. Two-square witness, target 3, cap 100,
threshold 250: six original levels reduce to four (target not met),
count bounds [0,2]. With resolve_count true, exact fallback returns
one and six levels. Report digests for these latter two requests:
992a3cac7dfa4623067da6826b052cacf83c075b209cf1c08044584fbf6b210a
350d6c1352dddb8966729729499b0858466a8b272b1ceec9b0878d1b05e8393b.
Certified square report:
c417e6ddc1f0ef556e52022d58a8222f21395e5a89d48915fb55c9c7f1633faa.

## Verification

    python -m unittest discover -s tests -p test_tga_multiresolution.py -v

6/6 new methods passed (0.125 s); 30/30 retained benchmark-slice
methods passed (6.318 s). 100 seeded level sets checked against a
separate contiguous-partition dynamic program, 124 H0/H1 diagram
matching checks over 62 matrices with exact counts inside reported
bounds, explicit fallback, single-call approximation, certified
nonexact barcode count, strict replay and input rejection.
The matching reference is exhaustive only on these small test diagrams,
not an independently maintained persistence implementation.
Ten retained earlier source/test files matched published hashes.
New tested Git blobs:
170cf09787849d876d8f97660d9aee20614ea94b
c10f6abed65631ccc5ed2a76adad4e7d6fcf6203

The earlier 129 pinned and three opt-in external methods were not rerun.
No new full checkout or independent acceptance. Actual task-specific
predictive benefit, efficient large-scale implementation, a validated
conventional-versus-topological selection rule and empirical evaluation
remain open. No evidence promotion, spending, trading, main, workflow,
deployment or release authority changes.
