# Cycle 4 — Enterprise commercialization and onboarding (2026-11-30)

## Customer demonstration

REMETHEON Reproducibility & Gap Review is a proposed fixed-scope service
powered by existing MathOS and HedgeOps-DTI components. The new static
demo generator rebuilds and replays the pinned commercial review packet
and the hypothetical scope scenario before rendering five acceptance
checks. A failed replay or failed check stops generation. The generated
HTML contains no script, form, external asset, tracking or payment endpoint.
It is a synthetic presentation, not a hosted product.

    python tools/customer_demo.py --mathos ../MathOS > customer-demo.html

Open the HTML locally. It records both source report fingerprints, six
positive and six negative mathematical cases, five missing-evidence
advisory controls, 8,192 finite dependency assignments, and the absence
of actual gate closure. The proposed price is USD 750, four labor hours
and a USD 25 compute ceiling, subject to agreement. No certification,
market performance, customer validation or delivery promise.

## Manual enterprise sales preparation

Target buyer hypothesis: research engineering or software quality lead
with one computational artifact that needs a reproducibility review.
Suggested discovery conversation: ask which artifact is difficult to
reproduce, what discrepancy is costly, the existing review process,
what evidence would be useful, who accepts a report, and who approves
procurement. Show the synthetic demo only after permission to engage.
Position as a scoped evidence review, not a replacement for Lean,
peer review, accredited assessment or a customer's security process.

A proposed four-stage process:

1. Discovery: establish one actual buyer problem; no unsolicited outreach.
2. Qualification: agree the claim, input size, expected result, permitted
   environment, rights, confidentiality, and delivery limits.
3. Approval: confirm independent technical review, cost ceiling, written
   scope, terms and explicit operator authorization before taking work.
4. Delivery: issue a bounded evidence report; obtain attributable customer
   acceptance privately; reconcile time, costs, fees, taxes and revenue.
   Negative/inconclusive results are valid if limitations are documented.

## Proposed measurable acceptance criteria

These are draft criteria for agreement, not an executed contract.

| Deliverable | Acceptance test | Actual status |
|---|---|---|
| Scope inventory | Every agreed source/input has revision or fingerprint, provenance and permitted use | Pending |
| Replay instructions | Exact environment and commands recorded; execution outcome recorded or reason unavailable | Pending |
| Test coverage | Every agreed bounded case has observed result or explicit not-run reason | Pending |
| Discrepancies | Every observed failure documented, including negative controls where agreed | Pending |
| Gap register | Every unresolved obligation has a named next step or explicit limitation | Pending |
| Delivery | Customer confirms agreed artifacts and limitations received; acceptance recorded privately | Pending |

Do not equate delivery acceptance with proof of a theorem or correctness
of all customer claims. Do not execute arbitrary customer code without
appropriate isolation. Keep all customer records outside public repositories.
Do not collect payment, deploy or spend without explicit approval.
No actual commercial gates closed by this cycle.

## Observed local validation

Baseline MathOS main 65f3925ea9c98acc8b54774c72d4300766ffdbf3,
HedgeOps main 56272853e607677f1d6f78ca4959d7f8a3170c14.
Reused exact pinned native source slice and Cycle 1–3 files; local Git blob
hashes matched recorded source blobs. 11 commercial pilot/review tests,
six scope tests, and six new customer-demo tests passed (23 methods total).
New tests cover replay failure, failed synthetic control, evidence binding,
deterministic output, and absence of scripts/forms/network-linked elements.
HTML generated locally; actual browser visual rendering, full repository
suites, Lean and independent customer/technical review remain untested.

Reproduce from HedgeOps with a trusted local MathOS checkout:

    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p 'test_commercial_*.py' -v
    python -m unittest discover -s tests -p test_pilot_scope.py -v
    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p test_customer_demo.py -v

MathOS upstream remains unchanged to avoid CI; no scheduled workflows,
paid API calls, deployment or customer contact introduced.
