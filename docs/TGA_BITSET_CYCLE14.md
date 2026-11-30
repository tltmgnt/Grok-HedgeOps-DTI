# Cycle 14 — Bounded bit-parallel exact gap oracle

Experimental, offline, standard-library only. This is a complementary finite
reference engine, not a replacement for MathOS's existing bounded antichain
solver or native finite oracle. No claim of SAT/BDD integration or improved
native runtime is made.

## Contract

Use tga_core.bitset.analyze(model) with schema 1, goal, and a claims mapping
in the existing authored monotone AND/OR workbench format. External leaves
are assumed true; open leaves are Boolean variables; derived claims are ORs
of nonempty AND routes. Validate the entire graph, including disconnected
cycles. Only the goal's reachable open leaves enter the truth table. Optional
labels and notes are preserved in the input fingerprint.

Bounds: 128 nodes, 512 dependency references, 16 reachable open leaves
(65,536 assignments) and 16,384 sets per output family. Larger inputs fail
without partial reports. The previous workbench and evidence-core limits
are unchanged.

The algorithm uses Python integers as bit vectors of Boolean assignments.
AND/OR combine entire vectors at once. A satisfying assignment is
inclusion-minimal exactly when no single selected leaf can be removed
while retaining satisfaction (monotonicity). A withholding assignment
blocks every route exactly when its complement is not satisfying; the
same immediate-subset minimality test applies. The algorithm therefore
returns all exact minimal completion and blocking sets under this model.
Truth-table and report fingerprints enable deterministic replay, not
authentication. The truth-table space still grows exponentially with
reachable open leaves; sparse antichain methods may be preferable.

## Verification

Run python -m unittest discover -s tests -p test_tga_bitset.py -v.

Six isolated tests passed locally in 0.068 seconds on one run:
100 seeded small-model comparisons with a separate scalar exhaustive
reference using strict-subset minimality; shared dependencies; already
supported and open-leaf goals; full 16-leaf AND/OR boundary; replay;
invalid graphs and resource bounds. The local module/test Git blob hashes
are 95ed8101be1c0ab9555ec6436626932d0146a4fb and
dbdade3048dca063507f2c08d438eca3ce6f45db.

Full repository checkout was blocked by local GitHub DNS. Native MathOS
comparison, performance benchmarking, integration with the workbench
and broader independent reproduction remain pending. No evidence
promotion, trading, spending, workflow or permission changes.
