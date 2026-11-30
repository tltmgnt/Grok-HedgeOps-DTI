# Cycle 11 — Epistemic provenance and local TECT interoperability

Experimental, offline and advisory-only. Depends on Cycle 9 and Cycle 10.

## Interface

`tga_core.provenance.review(model, events, register, bindings, asof, root)`
uses the existing repository-local evidence_tect.check.check function on the
entire register. Use only a trusted local checkout as root. No remote service,
identity provider, trading runtime, or canonical ResearchOS runtime is invoked.
The register and model are not mutated.

Each binding is keyed by an existing TGA external-evidence claim identifier:
`{"claim_id":"A","claim_version":1,"scope":"declared scope","evidence_id":"A"}`.
The mapping is authored by the caller; matching identifiers are not proof of
semantic equivalence. The adapter requires an active matching validation PASS,
source ID, artifact digest, claim version, scope, and a model time window no
wider than the corresponding evidence window. It checks declared dependencies
transitively for scoped validation and adverse evidence. It does not override
the native checker: malformed, expired, future, tampered, or unsafe register
records cause the whole call to fail rather than returning a partial result.

Missing or mismatched bindings, temporal invalidation, and blocked TECT
dependencies reopen TGA premises and expose affected downstream claims in the
projection. An affected target may retain alternate support. Temporal events
apply to the bound TGA premise, not to the native TECT register. Changes to a
TECT claim's support must be reflected in that register for native dependency
checks; this is not a cross-repository event synchronization service.

Declared lineage groups connect accepted premises sharing an actor, source ID,
group, or artifact digest, including transitive matches. Labels are normalized
by trimming and case folding. Separate groups do not imply independent
sources; shared groups do not establish fraud or contradiction. This diagnostic
does not implement higher-dimensional homology.

`replay(..., report)` reruns the checks and compares the complete report. All
promotion, execution, authentication and source-independence flags remain false.
Hashes identify content, not author identity or factual truth.

## Verification

Run from the repository root:

    python -m unittest discover -s tests -p test_tga_provenance.py -v
    python evidence_tect/check.py --self-test

Eight synthetic test methods passed against locally materialized Cycle 9/10
sources and the exact native checker blob
75bb4381446630c00b078a025d61c3934a91bf20. Native self-test passed as well.
Full repository and cross-repository validation remain outstanding; no native
MathOS integration or scientific validation is claimed.

Bounds: 64 claims, 256 evidence records, 256 reviews, 4096 dependency visits,
and the existing TGA graph/open-premise limits. Artifact reads are delegated
to the existing checker and assume a trusted local root and appropriately sized
files. No new dependencies, workflow, broker, deployment, permission, or
commercial gate changes.
