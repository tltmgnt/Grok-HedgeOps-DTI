"""Bounded, hypothetical withholding of projected premises; no evidence edits."""
import argparse
from copy import deepcopy
from itertools import combinations
from pathlib import Path

from tga_core import bitset, dynamic, fingerprint, strict_equal
from tools import tga_review as io, tga_inspect as view

MAX_SELECTED = 5
MAX_ASSIGNMENTS = 262144


def analyze(request, root=None):
    if not isinstance(request, dict) or set(request) != {'review', 'withhold'} or len(io.canonical(request)) > io.MAX_INPUT:
        raise ValueError('Expected bounded review and withhold request')
    review, selected = request['review'], request['withhold']
    if not isinstance(review, dict) or review.get('mode') not in ('metadata', 'tect') or review.get('resources', False) is not None:
        raise ValueError('Require metadata or TECT review with resources null')
    if not isinstance(selected, list) or not 1 <= len(selected) <= MAX_SELECTED or any(not isinstance(k, str) for k in selected) or len(set(selected)) != len(selected):
        raise ValueError('Select 1–5 distinct active projected premises')
    baseline = io.run(review, root)
    result = baseline['report']['result']
    snap = (result['evidence']['report']['projection']['snapshot'] if review['mode'] == 'tect'
            else result['evidence']['snapshot']['projection']['snapshot'])
    graph = snap['mathos_model']
    claims, goal = graph['claims'], graph['goal']
    if any(k not in claims or claims[k]['state'] != 'established_external' for k in selected):
        raise ValueError('Withholding requires active projected external premises')
    selected = sorted(selected)
    exact = result['exact']['report']
    # Conservative upper bound, including selected premises outside goal ancestry.
    work = exact['assignments_evaluated'] * 3**len(selected)
    if work > MAX_ASSIGNMENTS:
        raise ValueError('Aggregate counterfactual assignment budget exceeded')
    before, _ = dynamic._states(claims)
    rows, cuts = [], []
    for n in range(len(selected)+1):
        for removed in combinations(selected, n):
            projected = deepcopy(graph)
            for k in removed:
                projected['claims'][k]['state'] = 'open'
            after, _ = dynamic._states(projected['claims'])
            if any(after[k] and not before[k] for k in before):
                raise ValueError('Withholding unexpectedly increased support')
            gap = bitset.analyze(projected)['report']
            if after[goal] != ([] in gap['minimal_completion_sets']):
                raise ValueError('Scalar and bitset support disagree')
            if before[goal] and not after[goal] and not any(set(c) <= set(removed) for c in cuts):
                cuts.append(list(removed))
            rows.append({'withheld': list(removed), 'goal_supported': after[goal],
                         'newly_unsupported': sorted(k for k in before if before[k] and not after[k]),
                         'minimal_completion_sets': gap['minimal_completion_sets'],
                         'minimal_blocking_sets': gap['minimal_blocking_sets'],
                         'assignments_evaluated': gap['assignments_evaluated'],
                         'exact_report_sha256': fingerprint(gap)})
    report = {'schema': 'tga-counterfactual/1', 'request_sha256': fingerprint(request),
              'baseline_sha256': baseline['sha256'], 'projected_graph': graph,
              'baseline_supported_claims': sorted(k for k,v in before.items() if v),
              'selected': selected, 'scenarios': rows, 'assignment_upper_bound': work,
              'minimal_goal_disrupting_sets': cuts if before[goal] else None,
              'scope': 'Hypothetical withholding after baseline projection; not TECT dependency revalidation or causal inference',
              'release_disposition': 'HOLD', 'evidence_changed': False,
              'execution_authorized': False, 'promotion_authorized': False,
              'human_review_required': True}
    packet = {'report': report, 'sha256': fingerprint(report)}
    if len(io.canonical(packet)) > io.MAX_REPORT:
        raise ValueError('Counterfactual report exceeds size limit')
    return packet


def replay(request, submitted, root=None):
    if not strict_equal(submitted, analyze(request, root)):
        raise ValueError('Counterfactual report mismatch')
    return True


def render(request, submitted, root=None):
    packet = analyze(request, root)
    if not strict_equal(submitted, packet):
        raise ValueError('Counterfactual report mismatch')
    r = packet['report']
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
             '<meta name="viewport" content="width=device-width,initial-scale=1"><title>TGA counterfactual explorer</title>',
             '<style>body{font:16px/1.5 system-ui,sans-serif;background:#edf2f5;color:#172b3a;margin:0}main{max-width:1000px;margin:auto;padding:20px}section,details{background:white;border:1px solid #ccd6df;border-radius:8px;padding:14px;margin:12px 0}summary{cursor:pointer;font-weight:600;overflow-wrap:anywhere}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;text-align:left}td,th{padding:7px;border-bottom:1px solid #dae2e8;vertical-align:top;overflow-wrap:anywhere}th{background:#edf2f5}pre{white-space:pre-wrap;overflow-wrap:anywhere}h2{font-size:1.15rem}</style></head><body><main>',
             '<h1>Counterfactual topology explorer</h1><p><strong>Replay matched at export. Release HOLD.</strong></p><p>Hypothetical projected-premise withholding only. Not evidence revocation, causal inference, TECT revalidation or authorization. Keep private data local; reopening does not verify this file.</p>']
    parts.append(view.metrics('Baseline and sensitivity', {'Goal':r['projected_graph']['goal'], 'Selected premises':r['selected'], 'Scenario count':len(r['scenarios']), 'Minimal disruptive sets':r['minimal_goal_disrupting_sets'], 'Report SHA-256':packet['sha256']}))
    parts.append('<h2>Explore dependencies</h2>')
    for k,v in sorted(r['projected_graph']['claims'].items()):
        routes = ' OR '.join('('+' AND '.join(a)+')' for a in v['routes']) or 'No derived routes'
        parts.append('<details><summary>'+view.text(k)+' — '+view.text(v['state'])+'</summary><p>'+view.text(v.get('label',k))+'</p><p>'+view.text(routes)+'</p></details>')
    parts.append('<h2>Explore withholding scenarios</h2>')
    for s in r['scenarios']:
        label = ', '.join(s['withheld']) or 'None (baseline)'
        parts.append('<details><summary>'+view.text(label)+' — '+('supported' if s['goal_supported'] else 'unsupported')+'</summary>')
        parts.append(view.metrics('Changes', {'Newly unsupported':s['newly_unsupported'], 'Assignments evaluated':s['assignments_evaluated']}))
        for key in ('minimal_completion_sets','minimal_blocking_sets'):
            parts.append(view.table(key.replace('_',' ').capitalize(), ('Set',), ((v,) for v in s[key])))
        parts.append('</details>')
    parts.append('<details><summary>Complete replayed JSON</summary><pre>'+view.text(packet)+'</pre></details></main></body></html>\n')
    data = ''.join(parts).encode('utf-8')
    if len(data) > view.MAX_HTML:
        raise ValueError('Explorer exceeds HTML size limit')
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('request', type=Path)
    p.add_argument('--report', type=Path)
    p.add_argument('--output', type=Path)
    p.add_argument('--root', type=Path)
    args = p.parse_args()
    try:
        request = io.read_json(args.request, io.MAX_INPUT)
        if args.report is None and args.output is None:
            print(io.canonical(analyze(request, args.root)).decode())
        elif args.report is not None and args.output is not None:
            io.write_new(args.output, render(request, io.read_json(args.report, io.MAX_REPORT), args.root))
            print('EXPLORER_EXPORTED (replay matched; release HOLD)')
        else:
            raise ValueError('Use --report and --output together for HTML export')
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        p.exit(1, 'COUNTERFACTUAL_FAIL: '+str(exc)+'\n')


if __name__ == '__main__':
    main()
