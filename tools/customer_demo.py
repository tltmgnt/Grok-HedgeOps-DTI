"""Generate a local, synthetic customer demo from existing replayed evidence."""
import argparse
from html import escape
from pathlib import Path

import commercial_review as review
import pilot_scope as scope


def build_bundle(mathos_root):
    """Return the reviewed evidence, scenario and matching rendered HTML."""
    evidence = review.build(mathos_root)
    if not review.replay(evidence, mathos_root):
        raise ValueError("Review replay failed")
    scenario = scope.build(scope.DEFAULT)
    if not scope.replay(scenario):
        raise ValueError("Scenario replay failed")
    return evidence, scenario, _render(evidence, scenario)


def build(mathos_root):
    return build_bundle(mathos_root)[2]


def _render(evidence, scenario):
    r = evidence["report"]
    s = scenario["report"]
    p = r["pilot"]["report"]
    sample = p["mathos_demo"]["report"]
    positives = sample["positive_cases"]
    negatives = sample["negative_control_cases"]
    controls = p["hedgeops_missing_evidence_controls"]
    checks = [
        ("Correct synthetic cases match expected output", len(positives) == 6 and all(x["match"] is True for x in positives), "6 finite cases"),
        ("Deliberately incorrect cases detected", len(negatives) == 6 and all(x["match"] is False for x in negatives), "6 negative controls"),
        ("Missing evidence prevents execution", len(controls) == 5 and all(x["decision"]["regime"] == "UNKNOWN" and x["decision"]["execution_authorized"] is False for x in controls), "5 advisory controls"),
        ("Independent dependency calculation agrees", r["oracle"]["status"] == "PASS" and r["oracle"]["assignments_checked"] == 8192, "8,192 assignments"),
        ("Commercial gates remain open", r["commercial_gates_closed"] == 0 and s["commercial_gates_closed"] == 0 and not any(r[k] for k in ("customer_acceptance", "independent_review", "spending_authorized", "execution_authorized", "mathematical_certification")), "0 gates closed"),
    ]
    if not all(ok for _, ok, _ in checks):
        raise ValueError("Synthetic demo acceptance check failed")
    rows = "".join(f"<tr><td>{escape(label)}</td><td>{escape(detail)}</td><td>PASS</td></tr>" for label, _, detail in checks)
    routes = "".join(f"<li>{escape(x['id'].replace('_', ' ').title())}: {x['open_count']} open obligations</li>" for x in r["routes"])
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>REMETHEON | Reproducibility &amp; Gap Review</title>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<style>body{{font:16px/1.6 system-ui,sans-serif;background:#f5f7fa;color:#192638;margin:0}}main{{max-width:840px;margin:0 auto;padding:36px 20px}}h1{{font-size:clamp(28px,5vw,44px);line-height:1.1;letter-spacing:-.035em}}h2{{font-size:23px;margin-top:32px}}.tag{{color:#176a65;font-size:12px;letter-spacing:.12em;font-weight:700}}.box{{background:white;border:1px solid #d4dce7;border-radius:12px;padding:18px;margin:14px 0}}table{{width:100%;border-collapse:collapse}}td,th{{padding:10px 6px;text-align:left;border-bottom:1px solid #d4dce7}}td:last-child{{color:#176a65;font-weight:700}}code{{overflow-wrap:anywhere;font-size:12px}}small{{color:#475569}}@media print{{body{{background:white}}.box{{break-inside:avoid}}}}</style></head>
<body><main><p class="tag">REMETHEON / MATHOS × HEDGEOPS-DTI</p><h1>Reproducibility &amp; Gap Review</h1><p>A fixed-scope evidence review for research and software teams.</p>
<div class="box"><strong>Synthetic demonstration — not a live service or customer result.</strong><p>Reproduce a known computation, detect deliberate errors, identify missing evidence and document what still needs review.</p></div>
<h2>01 · Demonstration results</h2><div class="box"><table><thead><tr><th>Acceptance check</th><th>Observed scope</th><th>Result</th></tr></thead><tbody>{rows}</tbody></table><p><small>These are finite software checks, not mathematical certification, investment advice or independent assessment.</small></p></div>
<h2>02 · Commercial dependencies</h2><div class="box"><ul>{routes}</ul><p>All 13 actual commercial gates remain open. Counts are not readiness scores.</p></div>
<h2>03 · Proposed pilot</h2><div class="box"><p><strong>${s['inputs']['price_cents']/100:,.2f} proposed price</strong> · One computation · Up to four labor hours · Proposed $25 compute ceiling.</p><p>Subject to agreement on input rights, isolation, scope, costs and terms. No checkout, invoice or service commitment.</p><p><strong>Deliverables:</strong> versioned source and input inventory, commands and observed results, discrepancy register, limitations and next-step obligations.</p><p>Negative or inconclusive findings are acceptable when accurately reported.</p></div>
<h2>04 · Customer acceptance (pending)</h2><div class="box"><ol><li>Agree on the exact claim, source revision, expected results and bounded test cases.</li><li>Confirm rights, privacy, isolation, time and cost limits before accepting any input.</li><li>Deliver the agreed inventory, replay instructions, results, discrepancies and limitations.</li><li>Customer checks whether agreed scope was delivered; record acceptance privately.</li><li>Obtain attributable independent review and explicit operator approval before paid delivery.</li></ol><p>No customer approval, payment, spending or execution is authorized.</p></div>
<h2>Evidence references</h2><p><small>Native review packet SHA-256</small><br><code>{escape(evidence['sha256'])}</code></p><p><small>Hypothetical scope scenario SHA-256</small><br><code>{escape(scenario['sha256'])}</code></p><p><small>Fingerprints bind content, not authorship. Generated offline by replaying pinned sources. No tracking, forms, scripts or external assets.</small></p></main></body></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mathos", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(build(args.mathos))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        parser.exit(1, "DEMO_FAIL: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
