"""Render a strictly replayed unified TGA report as inert, local HTML."""
import argparse
from html import escape
import json
from pathlib import Path

from tga_core import strict_equal
from tools import tga_epistemic as unified, tga_review as io

MAX_HTML = 32 * 1024 * 1024
PREVIEW = 32


def text(value):
    if value is None:
        value = 'Not available'
    elif type(value) is float:
        value = format(value, '.6g')
    elif not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False)
    return escape(value, quote=True)


def table(title, headers, rows):
    rows = list(rows)
    head = ''.join(f'<th scope="col">{text(x)}</th>' for x in headers)
    body = ''.join('<tr>'+''.join(f'<td>{text(x)}</td>' for x in row)+'</tr>' for row in rows[:PREVIEW])
    note = f'<p>Showing {min(len(rows), PREVIEW)} of {len(rows)} rows; full report below.</p>'
    return f'<section><h2>{text(title)}</h2>{note}<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></section>'


def metrics(title, values):
    return table(title, ('Measurement', 'Value'), values.items())


def bar_weights(title, *series):
    names = sorted(set().union(*(values.keys() for _, values in series)))
    output = [f'<section><h2>{text(title)}</h2>']
    for name in names:
        output.append(f'<h3>{text(name)}</h3>')
        for label, values in series:
            value = values[name]
            output.append(f'<div class="bar"><span>{text(label)}</span><meter min="0" max="1" value="{value:.17g}"></meter><span>{value:.2%}</span></div>')
    return ''.join(output)+'</section>'


def policy(r, robust=False):
    p = r['policy']
    parts = [metrics('Advisory research policy', {'Status': r['status'], 'First action': p['action'] or 'STOP',
        'Remaining budget': r['remaining_budget'], 'Net objective (bits)': p['worst_net_bits' if robust else 'net_bits']})]
    branches = p['second_actions'] if robust else {k:v['next']['action'] for k,v in p['branches'].items()}
    parts.append(table('Conditional next actions', ('Observed outcome', 'Next action'), ((k, v or 'STOP') for k,v in sorted(branches.items()))))
    if robust:
        parts.append(table('Competing model values', ('Model', 'Gain (bits)', 'Expected cost', 'Net (bits)'),
            ((k, v['gain_bits'], v['expected_cost'], v['net_bits']) for k,v in sorted(p['scenario_values'].items()))))
    else:
        parts.append(table('First-action alternatives', ('Action', 'Immediate gain', 'Expected gain', 'Net (bits)'),
            ((v['action'], v['immediate_gain_bits'], v['expected_gain_bits'], v['net_bits']) for v in r['candidates'])))
    return ''.join(parts)


def calibration(r):
    return (metrics('Forecast coverage', {k:r[k] for k in ('scope','asof','forecast_count','resolved_count','unresolved_count')})
        + bar_weights('Posterior weights (assumed likelihoods)', ('Weight', r['posterior_model_weights']))
        + table('Descriptive scores — lower is better', ('Model / mixture','Brier','Log loss (nats)','ECE','Resolved'),
            ((k,v['brier'],v['log_loss_nats'],v['ece'],v['n']) for k,v in [('Adaptive',r['adaptive']),('Fixed prior',r['fixed_prior']),*sorted(r['models'].items())]))
        + table('Adaptive reliability bins', ('Lower','Upper','Count','Mean forecast','Observed frequency'),
            ((v['lower'],v['upper'],v['n'],v['mean_probability'],v['observed_frequency']) for v in r['adaptive']['bins']))
        + table('Chronological forecasts', ('ID','Forecast time','Prior labels','Adaptive probability','Fixed probability','Resolved'),
            ((v['id'],v['forecast_at'],v['prior_labels_used'],v['adaptive_probability'],v['fixed_probability'],v['resolved']) for v in r['predictions'])))


def dependence(r):
    return (metrics('Declared cluster coverage', {k:r[k] for k in ('declared_clusters','learning_updates','evaluated_records','evaluated_clusters','excluded_after_cluster_label')})
        + bar_weights('Ordinary versus dependence-capped weights', ('Ordinary',r['naive_model_weights']),('Capped',r['capped_model_weights']))
        + table('Assumed correlation sensitivity (not measured independence)', ('Assumed rho','Effective row count'), ((v['rho'],v['effective_n']) for v in r['effective_n_sensitivity']))
        + metrics('Equal-cluster scores', r['equal_cluster_metrics'] or {'Status':'No eligible outcomes'})
        + metrics('Conditional bootstrap — coverage not validated', r['bootstrap']))


def diagnostics(mode, result):
    if mode == 'epistemic':
        return (policy(result['robust']['report'], True) + metrics('Shared policy weight sensitivity (does not change policy)', result['shared_policy_weighted_net_bits'])
            + calibration(result['calibration']['report']) + dependence(result['dependence']['report']))
    r = result['report']
    if mode in ('information','robust'):
        return policy(r, mode == 'robust')
    if mode == 'calibration':
        return calibration(r)
    if mode == 'dependence':
        return dependence(r)
    r = r['result']
    if mode in ('metadata','tect'):
        snap = (r['evidence']['report']['projection']['snapshot'] if mode == 'tect'
                else r['evidence']['snapshot']['projection']['snapshot'])
        graph = snap['mathos_model']
        exact = r['exact']['report']
        def routes(v):
            return ' OR '.join('('+' AND '.join(a)+')' for a in v) or '—'
        parts = [metrics('Projected evidence graph', {'Goal':graph['goal'], 'Open leaves':exact['reachable_open_leaves'], 'Assignments evaluated':exact['assignments_evaluated']}),
                 table('Claim dependencies — AND within routes, OR between routes', ('Claim','Label','State','Routes'),
                       ((k,v.get('label',k),v['state'],routes(v['routes'])) for k,v in sorted(graph['claims'].items())))]
        for key in ('minimal_completion_sets','minimal_blocking_sets'):
            parts.append(table(key.replace('_',' ').capitalize(), ('Set',), ((v,) for v in exact[key])))
        if r['plan'] is not None:
            plan = r['plan']['report']
            parts.append(metrics('Resource review', {'Status':plan['status'],'Mandatory':plan['mandatory'],'Remaining':plan['remaining']}))
            parts.append(table('Pareto frontier', ('Tasks','Totals'), ((v['tasks'],v['totals']) for v in plan['pareto_frontier'])))
        return ''.join(parts)
    r = r['diagnostic']['report']
    if mode == 'structural':
        return (metrics('Relational recovery', {k:r[k] for k in ('universe_count','feasible_count','minimum_exact_order','minimum_local_order')})
            + table('Recovery by order', ('Order','Projection gap','Local gap'), ((v['order'],v['projection_gap'],v['local_gap']) for v in r['orders'])))
    if mode == 'persistence':
        return (metrics('Finite flag filtration', {'Vertices':r['vertices'],'Simplices':r['simplices'],'Rank oracle':r['rank_oracle']})
            + table('Persistence intervals (essential has no finite death)', ('Dimension','Birth','Death'), ((dim,v['birth'],v['death'] if v['death'] is not None else 'Essential') for dim in ('h0','h1') for v in r[dim])))
    raise ValueError('Unknown report mode')


def render(request, submitted, root=None):
    """Recompute; only render the fresh result, never unchecked supplied markup."""
    packet = unified.run(request, root)
    if not strict_equal(submitted, packet):
        raise ValueError('Unified report mismatch')
    r = packet['report']
    data = escape(json.dumps(packet, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False), quote=True)
    page = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>TGA local research inspector</title>
<style>body{font:16px/1.55 system-ui,sans-serif;color:#162536;background:#edf2f5;margin:0}main{max-width:1040px;padding:24px;margin:auto}h1{font-size:2rem;margin:0}h2{font-size:1.15rem}h3{font-size:1rem;margin:14px 0 4px}section,details{background:white;border:1px solid #cad5de;border-radius:8px;padding:18px;margin:16px 0}.notice{border-left:5px solid #a45c13;padding-left:14px}.scroll,pre{overflow:auto}table{border-collapse:collapse;width:100%;text-align:left}th,td{padding:8px;border-bottom:1px solid #d7e0e7;vertical-align:top;overflow-wrap:anywhere}th{background:#edf2f5}td{max-width:42ch}.bar{display:grid;grid-template-columns:minmax(80px,1fr) 2fr 80px;align-items:center;gap:12px}meter{width:100%;height:20px}code,pre{font:13px/1.5 monospace;overflow-wrap:anywhere}pre{white-space:pre-wrap}summary{cursor:pointer;font-weight:600}@media(max-width:540px){main{padding:12px}.bar{grid-template-columns:1fr 1fr 62px}}@media print{body{background:white}section{break-inside:avoid}}</style></head><body><main>
<h1>TGA local research inspector</h1><p><strong>Replay matched at export. Release HOLD.</strong></p><p class="notice">Advisory only. No claim certification, authenticated provenance, independent validation, spending, promotion or execution authorization. This static file may contain private research data; keep it local. It does not verify itself when reopened.</p>'''
    page += metrics('Report identity', {'Mode':r['mode'],'Request SHA-256':r['request_sha256'],'Report SHA-256':packet['sha256']})
    page += diagnostics(r['mode'],r['result'])
    page += '<details><summary>Complete replayed JSON report</summary><pre>'+data+'</pre></details></main></body></html>\n'
    encoded = page.encode('utf-8')
    if len(encoded) > MAX_HTML:
        raise ValueError('Inspector HTML exceeds size limit')
    return encoded


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('request', type=Path)
    p.add_argument('--report', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--root', type=Path)
    args = p.parse_args()
    try:
        request = io.read_json(args.request, io.MAX_INPUT)
        report = io.read_json(args.report, io.MAX_REPORT)
        io.write_new(args.output, render(request, report, args.root))
        print('INSPECTOR_EXPORTED (replay matched; release HOLD)')
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        p.exit(1, 'INSPECTOR_FAIL: '+str(exc)+'\n')


if __name__ == '__main__':
    main()
