# Cycle 30 — Platform consolidation and release-readiness gates

Release HOLD. This is an offline research candidate, not a production
release or independent scientific validation.

## Unified entry point

    python -m tools.tga_platform run request.json > report.json
    python -m tools.tga_platform replay request.json --report report.json
    python -m tools.tga_platform_verify

The nine previous epistemic request modes retain their existing inputs.
For counterfactual and resilience use an object with mode and request,
where request is the complete existing standalone module request.
For direct or nested TECT reviews supply the same trusted --root on run
and replay; reject it for other modes. The platform nests the unchanged
module result in tga-platform/1. It does not alter the old CLI, its packet
schemas, the old pinned verification profiles, or the visual inspectors.
Use the existing inspector commands with their original module reports;
the new platform envelope is not an HTML inspector input.

All packets have strict replay, existing input/report limits, no execution,
spending, promotion, deployment or mandatory-obligation waiver. Replay
detects divergence from the recomputed result, not source authorship.
Trusted code and local artifact roots remain required.

## Capability and limitation manifest

| Mode | Bounded capability | Limitation |
| --- | --- | --- |
| metadata | Temporal support, exact completion/blocking, advisory resources | Declared metadata is not authenticated |
| tect | Local artifact and register checks, projected support | No external provenance authentication or per-scenario native revalidation |
| structural | Finite relational recovery | Not a homological or empirical result |
| persistence | Finite H0/H1 flag filtration | No external package acceptance or market validation |
| information | One/two-step expected information utility | Authored joint probabilities and costs |
| robust | Shared deterministic bounded maximin policy | Declared scenario set only |
| calibration | Chronological Bayesian weighting, Brier/ECE/log loss | Supplied likelihoods, timestamps and labels |
| dependence | Declared cluster cap, effective-n sensitivity, conditional bootstrap | No verified independence or interval coverage |
| epistemic | Shared policy weight sensitivity | Declared identifier binding, no robust STOP override |
| counterfactual | Up to 32 projected withholding scenarios and minimal cuts | Not causal intervention |
| resilience | Up to 256 improvement plans and 37 declared failure scenarios | Hypothetical acquisition, not measured reliability |

## Observed verification

Python 3.13.5. Six new integration methods passed. Expanded pinned profile
staged 47 exact files; 129/129 scoped test methods passed with no skips,
expected failures or unexpected successes (16.059 s). Native TECT self-test
passed. Original synthetic ZIP digest unchanged:
cec110b038bbc65906628cd1115dc8287fc6514e050fd78b70e87bdfdc2ccfcc.
Local report SHA-256:
e74d3e024c1292d6771f34a65f61d02920038858512a9fb448b9669ebf91f9ce.
New tested source/test/verifier Git blobs:
b459eb5690c2051c3b9efa6c71e66e799e801904
3f719bc46c079b3af42cde79a0cad2e6b01c8bb9
e7afc5ac1a2076c1d6013cb28c63aa933152c13a

The new integration tests exercise all eleven modes, exact legacy nesting,
strict replay, duplicate-key rejection, trusted-root requirements, artifact
tampering on direct and nested TECT paths and a real CLI subprocess.
Sixty seeded four-premise route graphs compare counterfactual and resilience
baseline hashes, support and minimal cuts within the same failure horizon
when each premise has its own singleton domain and no improvements.
This is an equivalence check under those assumptions, not an independent
oracle or general causal validation.

The verifier itself and its invoked helper must be trusted. The new profile
does not execute the full repository suite, browser tests or actual MathOS
checkout acceptance. Original verification profiles remain available.
GitHub DNS resolution still prevents full local cloning.

## Acceptance gates (all required before proposing production release)

| Gate | Evidence / acceptance |
| --- | --- |
| Scoped deterministic reproduction | PASS in local retained source slice; independently rerun the 129-test profile from exact reviewed commit |
| Full repository regression suite | OPEN; run complete repository tests including existing HTTP, workbench and source-trust tests, record commands, environment and failures |
| Actual pinned MathOS checkout integration | OPEN; run native acceptance and inspect real decision-topology adapter with real typed objects; source-slice agreement is insufficient |
| Security and portability | OPEN; independent adversarial review of bounds, paths, export and replay, supported runtime/platform tests |
| Mathematical external comparison | OPEN; compare against separately maintained implementations and independently review assumptions |
| Prospective empirical evaluation | OPEN; preregister protocol before outcome access, compare stronger conventional baselines, report paired uncertainty and negative results |
| Evidence provenance and independence | OPEN; authenticated prospective labels, verified source families and scope, review dependence assumptions |
| Governance and release clearance | OPEN; human approval and distribution/rights review, explicit release decision by authorized maintainers |

The manifest does not automatically close any gate. Independent reviewers
must record their own actual observations and commit/source fingerprints.
No release or commercial gate closed. No main, workflow, evidence,
spending, trading or deployment authority changes.
