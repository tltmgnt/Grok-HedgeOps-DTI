# Cycle 8 — Operational optimization and recovery (2026-11-30)

## Audited scope and changes

MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 and HedgeOps main
290cbfa1f1688809256a9a80ca9f2ae534a128b2 at audit start. The commercial
oracle repeatedly scanned route masks and all gate bits during release
generation. It now enumerates supersets of each route mask into a bytearray,
then checks only present bits for immediate-subset minimality. The full
truth table and independent monotone Boolean model are retained, including
the existing 16-gate budget. No native MathOS engine, acceptance criteria,
authorization or commercial evidence was weakened.

Publication previously wrote directly to the destination, potentially
leaving a partial file on a failed write. It now stages a mode-0600 file
in the same trusted directory, flushes and fsyncs its contents, and creates
the final hard link exclusively, without replacing existing files.
Ordinary handled failures remove staging files. A filesystem supporting
hard links is required; unsupported operations fail rather than weakening
the protection. This is not power-loss durability: directory fsync is
not implemented, abrupt process termination may leave a staging file,
and actual cross-filesystem and Windows behavior remain untested.
Do not use an untrusted or publicly accessible output directory.

## Local paired benchmark

Python 3.13.5, one local runner, 15 paired trials, alternating order, after
warm-up of both variants. Workload: full deterministic synthetic release
build, excluding final output publication. The baseline oracle was loaded
from the exact Cycle 7 commercial_review.py blob
4e7284a1397c0ce5302a36fe96d1ad4f1e39c854; the current oracle was substituted
in the same release builder. Each of the 30 measured builds was compared
byte-for-byte against the Cycle 7 ZIP. Median wall and process CPU:

| Metric | Baseline | Optimized |
|---|---:|---:|
| Wall time | 130.749543 ms | 99.279021 ms |
| Process CPU time | 130.751974 ms | 99.259584 ms |

Approx. 24.1% reduction in median build wall time and process CPU time.
The result is specific to this finite synthetic workload and environment;
not a claim about all inputs, independent comparative superiority, cloud
billing, customer workloads or actual financial savings.

The unchanged 28,342-byte release SHA-256 is:
03e97b86e68c2303c80ab671d485872eedc534961b1f99552b6dce16345883b6

## Recovery rehearsal and tests

All 46 scoped unittest methods passed (40 previous and six new;
1.738 seconds observed). New tests independently compare exact minimal
completion/blocking sets across 60 seeded small route models, verify the
65,536-assignment 16-gate boundary, inject fsync and publication failures,
verify existing outputs are not overwritten, and recover a deliberately
truncated synthetic ZIP into a new destination without changing the damaged
artifact. CLI build and exact verification also passed.

Manual procedure (trusted local checkout and private output directory):
1. Run offline_release.py --mathos ../MathOS --verify damaged.zip.
2. Preserve the damaged artifact and investigate; do not overwrite it.
3. Run offline_release.py --mathos ../MathOS --output recovered.zip
   with a new path, then --verify recovered.zip.
4. Check expected fingerprint and record observed result.
5. Inspect unexpected .remetheon- staging files only after confirming no
   build is active; do not automatically delete anything.

No production data recovery, database restoration, RTO/RPO or uptime SLA
is established. Full repository clones were unavailable in the runner;
tests used the verified source slice and isolated fixtures. MathOS upstream
unchanged. Full installation, dependency, browser, Lean, security and
independent/customer validation remain open. All 13 commercial gates remain
open; launch HOLD. No paid APIs, schedules, deployment, payments or outreach.
