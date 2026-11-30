# Cycle 3 — REMETHEON commercial product preparation (2026-11-30)

## Proposed offer (not launched)
REMETHEON Reproducibility & Gap Review, powered by MathOS and HedgeOps-DTI.
A manual scoped review of one finite computational claim or test result,
including source/input inventory, replay, negative controls when appropriate,
discrepancies, TGA obligations, limitations, and a readable evidence handoff.
Negative and inconclusive results are valid outcomes. No new theorem, accredited
certification, investment advice, return, or acceptance is promised.
Reuse the existing MathOS [offer](https://github.com/tltmgnt/MathOS/blob/65f3925ea9c98acc8b54774c72d4300766ffdbf3/commercialization/OFFER.md):
proposed USD 750, at most four labor hours and a proposed USD 25 compute cap.
Actual workload, price, contractual scope, rights and capacity require review.
No private data, payment credentials, external customer code or brokerage data
should be committed to the public repository. Do not run customer code on CI.

## Competitive intelligence (public sources checked 2026-11-30)
- [Lean / Mathlib](https://lean-lang.org/learn/): formal verification and
  mathematical libraries. TGA review preparation is complementary, not a
  substitute for kernel proofs.
- [Code Ocean](https://docs.codeocean.com/osl-guide/publishing-on-code-ocean/the-verification-process/code-oceans-verification-process-for-computational-reproducibility-and-quality):
  reproducible computational environments and publication verification.
  Hypothesis: a bounded manual gap/discrepancy review could be useful before
  packaging an artifact, without requiring hosted computation.
- [ACM SIGMOD artifact evaluation](https://reproducibility.sigmod.org/):
  independent artifact evaluation and reproducibility badges. Prepare
  evidence for outside review, never claim ACM certification or affiliation.

These are alternatives and complements, not a ranking, comparative benchmark,
market-size estimate, or validated willingness to pay.

## Public IP and license boundary
At MathOS main 65f3925ea9c98acc8b54774c72d4300766ffdbf3 and HedgeOps main
9aea17e6d4ef515b03abcffac52dba15b9f234c3 both root LICENSE files have the same
Apache-2.0 blob 261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64. Existing public source
cannot be made confidential retroactively. No exclusivity, trademark clearance,
third-party license clearance, contributor ownership, or patentability inferred.
Before any distribution or paid delivery, inventory the actual dependencies,
assets and contributors; review license/NOTICE and attribution requirements;
confirm rights to input data, confidentiality, retention, access, contract and
trademark use with competent reviewers. Keep any newly developed proprietary
materials in an explicitly approved private location. Do not change licenses,
move code, or claim ownership as part of this cycle. See IP_BOUNDARY.md.
This is a preliminary inventory, not a legal opinion.

## Pilot scope and economics preview
Run from the HedgeOps checkout:
    python tools/pilot_scope.py > scenario.json
    python tools/pilot_scope.py --replay scenario.json
    python -m unittest discover -s tests -p test_pilot_scope.py -v

Optional --scenario accepts bounded exact JSON integer fields; use inputs from
the generated report as the starting template. No personal or customer fields.
The default is a hypothetical USD 750 price, four hours at USD 50/hour,
USD 25 compute, zero other direct costs, hypothetical fee 2.9% + USD 0.30,
USD 50 allocated overhead, and 40% modeled minimum surplus floor.
No provider fee quote, overhead, actual margin, taxes, refunds or demand verified.
Direct cost USD 247.05; total modeled cost USD 297.05; surplus before tax
USD 452.95 (60.39% truncated to basis points). Exceeding the proposed labor,
compute or assumed margin boundary yields RESCOPE. Even within modeled limits,
no authorization, payment, customer acceptance or business gate closure occurs.

## Customer acquisition: zero-spend experiment
1. Ask 3–5 research/software teams through existing professional contacts
   about their last reproducibility failure, time spent, and acceptance needs.
   No messages sent by this cycle; ask permission before outreach.
2. Show the synthetic Cycle 2 handoff; compare with current workflow.
3. Ask if the bounded deliverable and proposed price would be useful,
   and who approves procurement. Record actual responses privately, not guesses.
4. If one buyer requests a pilot, obtain input rights, privacy and agreed
   scope, deliverable acceptance, isolation, cost ceiling and terms.
5. Seek independent review and explicit operator approval before work,
   payment collection, external execution or expenditure.

Suggested interview prompts: What failed to reproduce? What evidence would
make a review actionable? How do you review artifacts today? What would a
successful bounded review save? Who decides and pays? Would you test a
fixed-scope pilot, and what conditions would matter?
No customer, revenue, signed scope or independent endorsement is asserted.

## Observed evidence
Local Python 3.13.5, reused pinned native source slice from Cycles 1 and 2.
11 previous commercial regression methods and six new scope tests passed,
17 total. CLI scenario generation and exact replay passed. Tests cover
integer rounding, exact threshold, cap and loss detection, invalid/extra
fields, and rehashed false authorization. Scenario SHA-256:
8df18b49b28cec67ca1eeebad2364aa1ccb116170d185d2e53067816fd37043c
Full checkout, browser, Lean and independent tests remain outstanding.
All 13 actual commercial gates remain open; no launch, paid API, scheduling,
payment or deployment introduced. MathOS upstream unchanged to avoid CI.
