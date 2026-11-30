# Cycle 9 — Evidence-aware TGA integration slice

Experimental, offline, advisory-only. This adds a canonical authored AND/OR claim model and adapters, not a new topology invariant, assurance controller or execution policy.

- tga_core.snapshot(model, asof): validate an explicit model, project usable external premises, list unavailable evidence and downstream claims affected, and fingerprint the snapshot.
- tga_core.analyze(model, asof, engine): reuse tools.tga_workbench.analyze and its native finite oracle. Load the engine using the existing pinned, trusted MathOS checkout instructions in TGA_MATHOS_WORKBENCH.md.
- tga_core.replay(model, asof, submitted, engine): recompute and compare the entire report, then call the existing workbench replay.
- tga_core.from_hedgeops(graph): validate the existing deterministic decision graph and author review obligations for each recorded HOLD blocker plus independent review. This is a new review task model, not a translation of the actual trade policy or proof that resolving a task clears a veto.

Model: schema "tga-core/1", goal identifier, claims mapping (state, routes, optional label/note), evidence mapping keyed by external-premise claim ID. Evidence records contain sha256, source, known_at, expires_at. Times must be timezone-aware. Evidence is usable only in [known_at, expires_at); missing, future or expired evidence reopens the premise. An affected downstream claim is not necessarily blocked: alternative OR routes may survive. Hashes bind the provided records; artifact contents and source identities are not authenticated. Active external premises are assumptions, not verified truths. No network, new dependencies, scheduler, provider or broker calls are added.

Limits match the native workbench: 64 claims, 256 dependency references, 10 open leaves, plus native solver/oracle limits. Over-budget or malformed models fail rather than returning partial success.

Example: T has routes [[A], [B]]. A is an external premise with a time-scoped evidence reference; B is open. When A expires, both A and B become candidate completion routes and both A and T are affected. This is a synthetic model-relative example.

Manual tests: python -m unittest discover -s tests -p test_tga_core.py -v

Five isolated snapshot tests cover time boundaries, propagation, alternative routes, fingerprint changes, cycles, dangling references, malformed metadata and budget rejection. Native MathOS and HedgeOps end-to-end integration, full repository tests, independent validation, provenance authentication and all commercial acceptance gates remain open. Workflows remain paused. No execution or promotion authority is granted.
