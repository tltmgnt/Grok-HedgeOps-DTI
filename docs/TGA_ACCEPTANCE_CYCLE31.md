# Cycle 31 — External reference checks and independent acceptance handoff

Release HOLD. The development author ran these checks locally. No independent
reviewer has signed off and no prospective empirical study has been completed.

## Reproduce on a reviewer-controlled, trusted checkout

Review this PR's exact commit, record git rev-parse HEAD and git status
--porcelain, Python/platform and dependency versions. Use a clean environment
without provider credentials, private evidence or networked execution.
The Cycle 30 baseline commit is 5d6f488cd6d5cc756a858bdf30eb074983159f97.
The new optional comparator requires NetworkX, SymPy and scikit-learn already
installed. Observed versions: 3.6.1, 1.14.0 and 1.8.0 respectively, Python
3.13.5. These are observed versions, not a dependency lock or installation
authorization. No dependency or workflow changes. The default pinned profile
remains standard-library-only.

    python -m tools.tga_platform_verify > platform.json
    python -m tools.tga_external_acceptance > external.json
    python -m unittest discover -s tests -p acceptance_external_tga.py -v

The last file intentionally has a non-default discovery name. Missing
external libraries fail the explicit optional checks; they are not a pass.
Preserve original stdout/stderr and exit status. Compare report fingerprints
and source hashes; a different Python/library version can change fingerprints.
Verify the actual semantic counts and outcomes as well.

## Observed development results

129/129 original pinned methods passed again, 47 exact pinned files,
TECT self-test passed and original archive fingerprint unchanged. Platform
report SHA-256 e74d3e024c1292d6771f34a65f61d02920038858512a9fb448b9669ebf91f9ce.
Three additional opt-in external checks passed. No full repository clone:
local GitHub DNS resolution still fails. GUDHI and Ripser were unavailable.

Fixed seed 3101: 80 symmetric integer dissimilarity matrices (1–8 vertices,
weights 0–4). NetworkX minimum spanning tree yields the full H0 positive
and essential barcode and zero-length pair count. NetworkX cycle bases
and SymPy GF(2) rank compute persistent H1 image dimensions as
rank(span(Z_s,B_t)) - rank(B_t) on 778 ordered filtration-level pairs.
All matched. These external primitives implement a different calculation
but this is not a complete separately maintained persistence engine and
does not compare zero-length H1 pairings. No general homology proof.

60 synthetic forecast streams with 12 rows each (10 resolved, two unresolved)
compare Brier and log loss against scikit-learn for three models and the
adaptive and fixed mixtures, 600 score checks, relative/absolute tolerance
1e-12. This checks score computation given supplied predictions, not
Bayesian weighting, prospective labels or generalization. The separate
Cycle 24 rational reference remains relevant for weighting.
Deliberately deleting an H0/H1 interval or perturbing either score caused
the expected comparison failure. These four negative cases are targeted
falsifiers, not comprehensive adversarial security testing.

Observed external report: docs/tga-external-comparison-cycle31.json
(report sha256 80fe0f6de3fc3e2e00e19716a2724ef67e701734f49c88b3e29dc4f05e7bf06e).
Tested source/test blobs:
d3f00f6ea46ae8d887afa9ba265c319f1ac019c3
ace54d39ae4a3ee27e62445bf3440b91090a651b

## Independent reviewer worksheet — deliberately unfilled

Reviewer identity/organization and conflict-of-interest disclosure:
[not supplied]
Reviewed exact commit, environment, source and artifact SHA-256:
[not supplied]
Command logs and counterexamples (store securely, reference digest):
[not supplied]

| Required gate | Falsification or failure criterion | Reviewer result |
| --- | --- | --- |
| Reproduction | any pin mismatch, failed/skipped expected test, changed archive without explanation | NOT_RUN |
| External references | H0/H1 mismatch, score error above specified tolerance, falsifier not rejected | NOT_RUN |
| Native integration | actual pinned MathOS loader, native completion/blocking and strict replay mismatch; typed decision adapter fails | NOT_RUN |
| Complete regressions | any relevant existing suite failure or unexplained exclusion | NOT_RUN |
| Security and portability | unauthorized side effects, traversal, mutation, replay bypass, unsafe export or resource failure | NOT_RUN |
| External persistence engine | positive/essential H0/H1 barcode disagreement on fixed comparable filtrations | NOT_RUN |
| Prospective effectiveness | protocol deviation, leakage, or failed preregistered effect criterion | NOT_RUN |
| Provenance and independence | unverifiable timestamps, labels or source-family claims | NOT_RUN |
| Governance and rights | missing human approval or distribution clearance | NOT_RUN |

For the full native gate, run the existing tools.tga_qualification
--mathos with a clean trusted checkout at the documented revision; also
exercise actual decision-topology adapter using real typed graph objects.
For full regressions use the repository's documented commands with all
required dependencies, not the 129-test slice. Keep failure logs, not just
pass/fail statements. An independent reviewer must actually perform and
attest their own checks. Neither a copied report nor a hash authenticates
the reviewer. No automatic gate closure or production release.

## Proposed prospective protocol and falsification

Before viewing held-out outcomes, lock the dataset manifest, forecast/label
availability times, target scope, exclusions, minimum sample/cluster count,
model versions, splits, scoring and uncertainty method with an independent
reviewer. Use licensed archived point-in-time records and blinded gap labels.
Compare metadata and strong conventional graph baselines (including triangle
counts, clustering and threshold sweeps) with otherwise identical TGA
features; primary endpoint held-out average precision for actionable evidence
gaps. Separate chronological test blocks with embargo and source-family
isolation. Predefine a minimum useful effect delta > 0 and a paired
uncertainty procedure with the reviewer, not after outcome access.
A proposed acceptance rule is lower bound of a preregistered paired interval
for improvement exceeding delta, with prespecified cost/error limits.
If this fails, report no demonstrated incremental value; do not claim
absence of all possible value. If leakage, inadequate clusters or protocol
deviation occur, mark the evaluation invalid/inconclusive and retain it.
Use a separate prospective protocol for research-resource efficiency with
mandatory-review-preserving baselines. This is a draft proposal, not a
registered protocol, a completed empirical study or market-return claim.

All independent acceptance gates remain open. No private data, paid
providers, trading, spending, evidence promotion, workflow, main branch,
deployment or release authority changes.
