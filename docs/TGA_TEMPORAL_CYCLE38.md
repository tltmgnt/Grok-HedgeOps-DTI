# Cycle 38 — Longitudinal topology monitor and research history

Release HOLD. Track observed changes in finite H0/H1 rank invariants across
successive complete snapshots. No claim of zigzag persistence, identification
of the same homology class over time, statistical change-point inference,
semantic gap discovery, or causal inference.

## Contract

    python -m tools.tga_temporal request.json > report.json
    python -m tools.tga_temporal request.json --report report.json

Request contains policy and frames. Policy fields: vertices (ordered unique
IDs, 1–16), query_birth and query_death (integer filtration ticks, 0–1000,
birth <= death), min_rank and change_threshold (positive integers <=120),
verify_exact (Boolean). Query endpoints are filtration levels, not dates.
Each of 1–64 frames has at, known_at (canonical UTC timestamps) and matrix
(existing persistence contract). Frame times must strictly increase;
known_at <= at. Vertex order, identities, matrix construction and timestamps
are caller declarations, not authenticated. Vertex set size must be fixed.
CLI uses existing bounded strict JSON reader. No database, network ingestion,
live monitoring or automatic alert delivery.

Reuse the Cycle 37 exact incremental engine; optionally compare full packets
with the original engine. For each snapshot compute H1 rank at the specified
filtration pair (s,t), the number of intervals with birth <= s and death > t
(or essential death). The observed condition is rank >= min_rank. Record
consecutive observed conditions as episodes with first/last observed time,
number of observations and first subsequent clear observation (null if
none in the input). Neither the onset nor the resolution time is inferred
between snapshots. No claim that the same loop remains present throughout.

For each adjacent pair of snapshots and each of H0/H1 compute the maximum
absolute difference of ranks at filtration pairs s<=t. Scan the union of
both level sets. Ranks are constant between critical filtration levels,
so this includes a maximizing pair for the finite domain. Return the
first maximizing witness in lexicographic order, or null for zero change.
Raise an advisory change flag when either maximum reaches the specified
threshold. Also count changed undirected edge weights, even if ranks
are identical. This is a deterministic rank-difference score, not a
bottleneck distance, calibrated anomaly probability, or proof of unchanged
graphs when zero. No future snapshot is used in a record.

Each record hashes the current frame, persistence report, and previous
record hash (initially the policy digest). Strict replay reconstructs
every record and episode from supplied snapshots. Appending frames leaves
previous record hashes unchanged, although the complete report and episode
summaries can change. The hash chain is not an authenticated append-only
store: a trusted retained head and policy, exact request and code revision
are needed to detect retrospective replacement. No claim of signer
authentication, durable memory or proof of evidence validity.

## Synthetic example

Four vertices, side weights 100, diagonals 900; a filled variant lowers
one diagonal to 100. Five dated frames January 1–5 2026: filled, square,
square, filled, square. Query rank H1(100,500), minimum 1, change threshold 1.

| Date | H1 query rank | H1 max rank change | Edge changes |
| --- | ---: | ---: | ---: |
| Jan 1 | 0 | n/a | n/a |
| Jan 2 | 1 | 1 | 1 |
| Jan 3 | 1 | 0 | 0 |
| Jan 4 | 0 | 1 | 1 |
| Jan 5 | 1 | 1 | 1 |

H0 max rank difference zero throughout; three change alerts; two observed
episodes. First episode observed on Jan 2–3 and clear on Jan 4. Second
observed Jan 5 with no later clear observation. Exact crosscheck PASS.
Synthetic report SHA256:
20782bfe508eb1599b8033417859750daa94fadc704f2aa59122c2c9085ab113
Final chain head:
6b75a97ba73b2bf5d2a6dacf7e3c386811de834114007318e590fd9bfcfb8d6e

## Verification

    python -m unittest discover -s tests -p test_tga_temporal.py -v

Python 3.13.5: 6/6 new methods passed (0.049 s); 42/42 retained benchmark
methods passed (6.643 s). Separate CLI replay PASS. Tests cover observed
episodes, prefix invariance, chain links, 60 seeded matrix pairs with 120
H0/H1 maximum-rank comparisons against a full integer-grid enumeration,
edge changes without rank changes, invalid chronology and identity,
optional exact verification and strict replay tamper rejection. The
rank comparison reference uses the original engine's barcodes and is not
an independent persistence implementation. Fourteen retained earlier
source/test blobs matched published hashes. Tested new blobs:
b532eff5e13d272689af195afe23530de33cd88e
12e5d6de0201449e1d0f51bf6f8e680814d77932

The earlier 129 pinned and three opt-in external tests were not rerun.
This is a standalone module, not integrated with the unified platform or
semantic evidence projection. No live monitoring, validated anomaly
threshold, independent acceptance, prospective research utility or full
repository regression claim. No workflow, main, evidence promotion,
spending, trading, deployment or release changes.
