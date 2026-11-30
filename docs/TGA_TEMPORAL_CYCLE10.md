# TGA Cycle 10 — Temporal gap review

Stacked on the Cycle 9 evidence-core change. Offline, advisory, model-relative.

## Contract

- temporal_snapshot(model, events, asof) validates the Cycle 9 authored graph and a bounded list of up to 256 events. Each event has claim, evidence_sha256, known_at, kind (REVOKED or CONTRADICTED). Bind events to the original external evidence digest and claim. Reject duplicates, unknown claims, mismatched digests and events predating the evidence. Events at or before asof reopen the affected premise; future events do not change that snapshot. Invalid input, including malformed future events, fails closed.
- compare(model, events, before, after) evaluates availability in the same fixed AND/OR graph at strictly increasing times, recomputes descendants of changed premises, and checks the result against a full evaluation using the same evaluator. Report affected evaluation set separately from claims actually gaining or losing support. Open leaves count as not currently supported, not impossible.
- analyze_at delegates exact completion and blocking sets to the existing native MathOS workbench (requires its pinned checkout and oracle).
- replay recomputes the entire temporal delta from model, times and supplied events known by those times. Future events intentionally do not affect the report fingerprint. No event is authenticated, and neither the replay nor the full recalculation check is an independent oracle.

Example: T = C OR B; C = A. A and B initially have usable evidence. Revoke A: A and C lose support, T is reevaluated but remains supported through B. If B also expires, T loses current model-relative support.

## Verification and limitations

Six isolated unittest methods passed on the exact Cycle 9 core blob, covering alternative paths, contradiction plus expiry, no lookahead, event validation, replay tampering and evidence becoming available. Run python -m unittest discover -s tests -p test_tga_dynamic.py -v.

No persistent event store, reinstatement, authentication, proof promotion, trading, automated scheduling, new dependencies or workflow changes. This is a two-time comparison on a fixed model; it validates and constructs full snapshots and performs a full cross-check each time, so no end-to-end performance gain is claimed. No independent empirical validation. Native adapter tests, broader benchmarks, critical blocker ranking, ResearchOS integration and full repository tests are outstanding.
