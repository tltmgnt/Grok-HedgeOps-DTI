# Cycle 42 — Semantic evidence and research obligation binding

Release HOLD. Join fixed-threshold hypothetical structural interventions
to an authored AND/OR research graph and existing local TECT evidence
review. Mathematical closure does not complete a research obligation.

## Interface

    python -m tools.tga_obligations request.json --root TRUSTED_LOCAL_ROOT > report.json
    python -m tools.tga_obligations request.json --root TRUSTED_LOCAL_ROOT --report report.json

Request fields:
- topology: exact Cycle 41 localization request, with 0–8 candidates
  and additive abstract integer costs, budget, used and reserve.
- review: model, events, register, bindings, asof as in the existing
  tga_core.provenance.review contract. Trusted local root is required.
- obligations: map covering exactly the distinct obligation IDs referenced
  by candidates. Each record has premise, claim_id, claim_version,
  scope, acceptance, falsifier. Acceptance and falsifier are required
  nonempty authored text (up to 500 stripped characters), not executable
  adjudication predicates. A premise must be a reachable leaf of the
  authored goal. The declared TECT identity, version and scope must
  match the supplied register. If the premise has an existing evidence
  record, its binding must match that identity, version and scope.
  Repeated obligations may share a premise but cannot give it conflicting
  register identities. No proof of semantic equivalence, independence,
  or correctness of the edge-to-obligation correspondence.

Existing TECT checker verifies local artifacts, register consistency,
current version, time, scope, evidence windows and declared dependency
requirements; the provenance adapter reopens unavailable or contested
premises and accounts for explicit digest-bound revocations. A checker
failure aborts. This is actual reuse of the local checker, not a mock
or authentication of external actors. Trusted local root and inputs
are required; do not use untrusted or concurrently modified artifacts.
No real register, claim, evidence or file is updated by analysis.

## Conditional planning

First compute the current Boolean support state from the evidence-filtered
projection. Separately enumerate the Cycle 41 hypothetical topology plans.
For each plan collect its distinct obligation IDs and unavailable premises.
In a private temporary copy of the projected graph, assume these
premises become available, and recompute all authored dependency routes.
Report the assumed premises, conditional goal support and newly supported
claim IDs. These are explicit WHAT-IF assumptions, not inferred validation,
future TECT state simulation, satisfaction of target TECT dependencies,
or a claim that an accepted edge implies scientific truth. New scoped
evidence and actual review would be required before any future change
to the real projection. An empty blocker list for a never-evidenced open
premise does not mean available. Current availability remains explicit.

Report the geometric optimum from Cycle 41, the minimum-cost feasible
conditional semantic goal plans, and the minimum-cost feasible joint
plans satisfying both conditional goal support and zero H1. Return all
tied plans in the declared universe or null cost / empty plans if none.
The semantic-only comparison still uses the declared edge-candidate
universe, not arbitrary research tasks. Shared obligation IDs do not
discount per-edge costs. No optimization beyond enumerated candidates.
Zero H1 is an explicitly modeled toy target, not a research-quality score.
All execution, promotion, spending and obligation completion flags remain
false. Strict replay rechecks the actual local artifacts and recomputes
the entire packet. Request and formatted output are bounded to 1 MiB.

## Synthetic demonstration

Square graph, two diagonal candidates C0 cost 2 bound to premise B,
C1 cost 3 bound to premise C. Goal G = (A AND B) OR C.
A has a matching current local validation artifact; B and C are open.
Available units 8. Geometric optimum C0, conditional joint optimum C0;
current goal unsupported. After a digest-bound revocation of A, the
geometry packet is identical, but C0 can no longer conditionally
satisfy the goal. Joint optimum becomes C1 at cost 3. Reducing available
units to 2 leaves no feasible joint plan. In an alternative AND-only
goal A AND B AND C with available units 3, a geometric repair is feasible
but no joint plan is feasible. No obligation has actually completed.

Baseline report SHA256:
a4f6907f56ca7cf548897e713a8cb6b26240f897e1467833b3a55f9a2f6ede88
Revoked report SHA256:
19eb31ea17e3a4a0b02fd86cacf83bd4752ab827267f1680ddb171f2fb9b7569

## Verification and limitations

    python -m unittest discover -s tests -p test_tga_obligations.py -v

Python 3.13.5: 6/6 new methods passed (0.038 s). Retained benchmark
slice: 66/66 methods passed (10.023 s). Separate CLI replay PASS.
Existing TECT self-test PASS. Tests exercise real synthetic local artifact
digest checks, explicit future assumptions, revocation sensitivity,
topology/semantic disagreement, scope/version/coverage/leaf validation,
nonmutation and strict replay. All 25 pre-existing retained source/test
files matched the candidate's published Git hashes, including dynamic,
provenance and evidence_tect/check.py. New tested Git blobs:
9b937e87fc1f48417b308c12ec923d84ced7672f
bf3b1e53a84127529a298c2f78e6296dbead9408

The prior 129 pinned and three optional external acceptance methods were
not rerun. Full clone still fails GitHub DNS in the local environment.
Standalone module, not unified platform integration. No independent
authentication, evidence acquisition, external ResearchOS runtime
verification, empirical validation or full repository acceptance.
No main, workflow, evidence promotion, spending, trading, deployment
or release authorization changes.
