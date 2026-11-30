# Cycle 35 — Multilevel topology representation and cost benchmark

Release HOLD. Synthetic bounded comparison, not empirical utility validation.
The existing platform, algorithms, and earlier benchmark outputs are unchanged.

## Reproduce

    python -m tools.tga_compression
    python -m tools.tga_compression --profile
    python -m unittest discover -s tests -p test_tga_compression.py -v

Seed 3501: two authored eight-vertex multilevel square-pair witnesses,
plus 60 symmetric dissimilarity matrices with 4–8 vertices and weights
0,100,300,500,900. No metric axioms beyond the existing engine contract.
Compare an independent conventional level-wise descriptor (vertex count,
sorted weights, and per-level component count, sorted degrees, sorted
triangle incidences and four-clique count) with rank-checked H1 positive
and essential interval pairs, finite-duration summary (count, maximum,
sum) and exact interval multiplicity triples. The conventional extractor
uses the existing input validator but does not call persistence or
compute a rank reduction. It is not the full Cycle 33 feature vector.
The descriptors have different information content; relative size is
not lossless compression of the conventional representation or graph.
The barcode excludes zero-length pairings and H0. It preserves H1
persistent ranks, not the complete input or all research-relevant data.

## Observed results

| Representation | Sum of compact JSON bytes over 62 records |
| --- | ---: |
| Level-wise conventional | 15647 |
| H1 interval pairs | 626 |
| H1 multiplicity triples | 664 |
| Finite-duration summary | 571 |

These sums exclude wrapper keys, report metadata and inter-record
delimiters, and are representation-specific, not general storage or
communication guarantees. Multiplicity encoding reconstructed all
62 barcodes exactly but was larger than plain pairs on this corpus.
There were 20 distinct barcodes, 14 distinct summaries, and 4 summary
groups containing different barcodes. The compact summary is lossy.

Explicit example: two disjoint squares, with cross edges entering at
900. First barcode [100,300), [200,600); second [150,350), [250,650).
Both have duration summary [2,400,600], but their persistent rank
profiles differ. Do not substitute the summary for full intervals in
tasks requiring birth/death timing.

Local profile (Python 3.13.5, same 62 matrices, five sequential batches,
median wall-clock extraction time; separate tracemalloc pass with batch
outputs retained, excluding corpus allocation):

| Extraction | Median batch ns | Peak traced Python bytes |
| --- | ---: | ---: |
| Conventional | 14422641 | 126048 |
| Rank-checked H1 including three encodings | 22968072 | 50724 |

Topology output was smaller and traced allocation peak lower, but
extraction slower on this run. The conventional extractor and topology
engine perform different tasks; the latter includes internal H0/H1 rank
checks. Not a pure reduction algorithm comparison. No OS RSS, cold-start,
cross-platform, isolated memory, or statistically independent timing
study. Timing and traced memory are environment-specific and outside
the deterministic report fingerprint. No speed or accuracy advantage
established for a real research problem.

## Verification

24/24 tests passed in the retained benchmark slice (6.692 s), including
six new methods: shifted-barcode collision, all 62 exact reconstructions
and essential/duplicate interval decoding, conventional extraction
without persistence, 12 seeded vertex permutations, malformed/oversized
multiplicity rejection, reproducible audit. Eight pre-existing source
and test files matched published Git blob hashes. Tested new blobs:
70a666f7437a665851b39351d2efc3d85dfc9e4c
9cbcd460a868ddd72383e34cb14f9507c1b4069c

Corpus SHA256 3a49491eb41ab59a96ff139045be9ab7435a98c94339795e6f5e2efa1fc5ddd0.
Deterministic audit SHA256 b130e7f6dd7297b6f95274e57424d95875be04724af507b29c9e5c52aa91c556.

The original 129 pinned and three opt-in external tests were not rerun.
Full local clone still fails GitHub DNS. Actual task-level predictive
accuracy, external reproducibility, scale, and prospective evaluation
remain open. No evidence promotion, spending, trading, main, workflow,
deployment or release authority changes.
