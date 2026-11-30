# Cycle 37 — Incremental persistence streaming

Release HOLD. This is exact finite H0/H1 analysis of successive complete
matrix snapshots, not a time-persistence or zigzag-persistence construction.
No data ingestion service, authenticated evidence stream, or trading access.

## Interface

    python -m tools.tga_stream request.json > report.json
    python -m tools.tga_stream request.json --report report.json

Request: matrices (1–64 complete symmetric integer dissimilarity matrices
under existing persistence limits), verify_exact (Boolean). The CLI uses
the existing bounded strict JSON reader. Stream.update(matrix) is also
available for sequential trusted local calls without retaining a history
of results. The caller owns vertex identity (positional indices), ordering,
and snapshot consistency; no event-time verification, concurrent mutation,
thread safety, late-event reconciliation, or incremental evidence projection.
A vertex-count change invalidates the previous cache. No cache file format,
external cache import or service is added.

## Exact reuse and checks

Rebuild the deterministic weighted simplex order (vertices, edges, triangles).
Compare against the immediately preceding order, including weights. Reuse
only the longest identical prefix of reduced columns. Its boundary row
indices agree because faces precede their cofaces. Each reduction column
depends only on its boundary and earlier reduced pivot columns; induction
over the identical prefix gives identical reduction there. Reconstruct
the pivot dictionary from the prefix and reduce the remaining columns.
Reconstruct all bars and zero-length pairing counts on every update.
This is prefix reuse, not arbitrary dynamic matrix reduction or a vineyard.

Rank checks use the prior independently computed rank invariant values
keyed by the exact ordered pair of edge masks, with fixed vertex count and
lexicographic edge indexing. Such masks uniquely specify the two finite
flag complexes and inclusion; numeric levels alone are not a valid key.
Recompute expected H0/H1 ranks for new mask pairs via the existing
finite-field rank primitive and compare ALL level-pair ranks against
the new barcode, including cache hits. Only commit the cache after
all checks succeed. No caller-owned report or matrix is retained.
A corrupt trusted runtime or modified internal cache is outside this
contract. Reuse is not fresh independent calculation of cached values.
The full original engine can optionally cross-check each complete packet
including zero-length pairs; without this option explicitly report
NOT_RUN. Strict replay recomputes from a fresh cache. The bounded
batch API retains at most 64 results; the streaming class retains only
the previous reduction and at most 528 rank pairs (32 levels).
Every frame still enumerates/sorts simplices and scans levels.

## Observed development measurements

Three sequences of 64 eight-vertex frames based on the Cycle 35
two-square witness. Repeat = identical matrix; late = alternate cross-edge
(0,4) between 900 and 950; early = alternate edge (0,1) between 100 and
120. All 192 full frame packets matched the existing exact engine.
Each sequence starts with a fresh cache.

| Sequence | Reused / total reduction columns | Reused / total rank pairs | Exact median ms | Streaming median ms |
| --- | ---: | ---: | ---: | ---: |
| Repeat | 5796 / 5888 | 1323 / 1344 | 43.697 | 21.441 |
| Late | 1764 / 5888 | 1323 / 1568 | 53.285 | 38.769 |
| Early | 504 / 5888 | 1323 / 1568 | 45.653 | 31.822 |

Nine local paired batches, alternating measurement order; wall clock
with output lists retained, fresh cache per streaming batch, no optional
exact cross-check in the timed streaming path. Exact path invokes the
original full engine for each frame. Streaming returns extra reuse
counters. Timings exclude input construction, file IO and batch wrapper.
These are deliberately favorable repeated/alternating patterns, not
independent population samples. No general speedup, worst-case bound,
or OS memory guarantee. Earlier modifications can invalidate almost
the entire reduction, and arbitrary changes can invalidate rank caches.

Exact-crosschecked stream report fingerprints:
repeat c466388df3e77e7249dfc176541d4d6a1c8bbaa635d4045078079f1d1a87a44c
late fa7ca86aad41f7ab4a8aed85564e40d081db8948e897e56ccbc47e808dc500a9
early 7dbdf504c0facd5374d4316ba8116fe32d05587d351256bd1169b14ce13c541c

## Verification

    python -m unittest discover -s tests -p test_tga_stream.py -v

Python 3.13.5: six new methods passed (0.104 s), 36/36 retained
benchmark-slice methods passed (7.270 s). Tests compare 100 seeded
updates (including vertex-count changes) against the original exact
engine, repeated snapshots, late change reuse, injected rank failure
with cache rollback, detached result mutation, invalid input, no hidden
exact call, strict replay and optional exact verification. The original
engine shares mathematical primitives; this is equivalence testing,
not independent implementation certification.

Twelve pre-existing source/test files match their published blob hashes.
Tested new Git blobs:
660acf5ad944a364b323d180e5da8d18fe48a06d
07c77394f8249ad94db567a2615b1b89198be61d

Previous 129 pinned and three optional external tests were not rerun.
Full repository and actual native checkout acceptance remain open.
The new CLI is standalone, not wired to the unified platform or live
evidence systems. No workflow, spending, trading, evidence promotion,
main, deployment or release authorization changes.
