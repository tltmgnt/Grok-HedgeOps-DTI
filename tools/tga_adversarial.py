"""Robust joint topology/obligation planning under declared premise failures."""
import argparse
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path

from tga_core import fingerprint, strict_equal
from tga_core.dynamic import _states
from tools import tga_obligations as obligations, tga_prospective as io


def analyze(request, root):
    io.keys(request,'review domains failure_limit stress')
    if len(json.dumps(request,allow_nan=False).encode())>io.MAX_BYTES:
        raise ValueError('Request exceeds size limit')
    baseline = obligations.analyze(request['review'],root)
    b = baseline['report']
    claims = b['evidence']['report']['projection']['snapshot']['mathos_model']['claims']
    goal = request['review']['review']['model']['goal']
    reachable,pending = set(),[goal]
    while pending:
        key = pending.pop()
        if key not in reachable:
            reachable.add(key)
            pending.extend(d for r in claims[key]['routes'] for d in r)
    leaves = {k for k in reachable if claims[k]['state']!='derived'}
    domains,limit,stress = (request[k] for k in ('domains','failure_limit','stress'))
    if not isinstance(domains,dict) or set(domains)!=leaves or not io.integer(limit,0,2):
        raise ValueError('Require failure domains for every reachable premise')
    for labels in domains.values():
        if not isinstance(labels,list) or not 1<=len(labels)<=8 or any(not io.ident(v) for v in labels) or len(set(labels))!=len(labels):
            raise ValueError('Invalid failure domain membership')
    names = sorted({v for labels in domains.values() for v in labels})
    if len(names)>8:
        raise ValueError('Failure domain bound exceeded')
    # Preserve already declared correlated lineage, without claiming that
    # otherwise distinct groups are independent or exhaustive.
    for group in b['evidence']['report']['declared_lineage_groups']:
        members = sorted(leaves.intersection(group))
        if len(members)>1 and not set.intersection(*(set(domains[k]) for k in members)):
            raise ValueError('Shared declared lineage requires a common failure domain')
    if not isinstance(stress,dict) or len(stress)>8:
        raise ValueError('Expected at most eight named stress scenarios')
    scenarios = []
    for size in range(limit+1):
        for failed in combinations(names,size):
            scenarios.append({'kind':'domains','failed_domains':list(failed),
                              'withheld':sorted(k for k in leaves if set(domains[k]).intersection(failed))})
    for name,withheld in sorted(stress.items()):
        if not io.ident(name) or not isinstance(withheld,list) or not withheld or any(not io.ident(k) or k not in leaves for k in withheld) or len(set(withheld))!=len(withheld):
            raise ValueError('Invalid named stress scenario')
        scenarios.append({'kind':'stress','name':name,'withheld':sorted(withheld)})
    mapping = {c['id']:b['obligations'][c['obligation']]['premise'] for c in request['review']['topology']['candidates']}
    geometry = {tuple(r['candidates']):r for r in b['geometry']['report']['plans']}
    actual = {k for k in leaves if claims[k]['state']=='established_external'}
    withheld = [set(s['withheld']) for s in scenarios]
    rows, options = [], [[] for _ in scenarios]
    for plan in b['plans']:
        ids = plan['candidates']
        acquired = {mapping[k] for k in ids}
        failures, semantic_failures, geometry_failures = [],[],[]
        worst_h1 = 0
        for i,lost in enumerate(withheld):
            available = (actual|acquired)-lost
            hypothetical = deepcopy(claims)
            for k in leaves:
                hypothetical[k]['state'] = 'established_external' if k in available else 'open'
            states,_ = _states(hypothetical)
            # Selected failed acquisitions cannot supply their proposed edges.
            # Original graph edges are held fixed in this stress model.
            surviving = tuple(k for k in ids if mapping[k] in available)
            h1 = geometry[surviving]['target_h1_dimension']
            worst_h1 = max(worst_h1,h1)
            if not states[goal]:
                semantic_failures.append(i)
            if h1:
                geometry_failures.append(i)
            if not states[goal] or h1:
                failures.append(i)
            elif plan['within_budget']:
                options[i].append((plan['cost'],ids))
        if (0 not in semantic_failures)!=plan['hypothetical_goal_supported'] or (0 not in geometry_failures)!=(plan['target_h1_dimension']==0):
            raise ValueError('No-failure baseline disagreement')
        rows.append({'candidates':ids,'cost':plan['cost'],'within_budget':plan['within_budget'],
                     'failed_scenarios':failures,'semantic_failures':semantic_failures,
                     'geometry_failures':geometry_failures,'worst_h1_dimension':worst_h1,
                     'survives_all':not failures})
    def best(pairs):
        cost = min((c for c,_ in pairs),default=None)
        return {'minimum_cost':cost,'plans':[ids for c,ids in pairs if c==cost]}
    robust = best([(r['cost'],r['candidates']) for r in rows if r['within_budget'] and r['survives_all']])
    per_scenario = [best(v) for v in options]
    if per_scenario[0]!=b['joint']:
        raise ValueError('Nominal optimum disagreement')
    costs = [v['minimum_cost'] for v in per_scenario]
    report = {'schema':'tga-adversarial/1','request_sha256':fingerprint(request),'baseline_sha256':baseline['sha256'],
              'current_goal_supported':b['current_goal_supported'],'scenarios':scenarios,'plans':rows,
              'plan_scenario_evaluations':len(rows)*len(scenarios),'nominal_joint':b['joint'],'robust_joint':robust,
              'perfect_foreknowledge_scenario_optima':per_scenario,
              'perfect_foreknowledge_worst_cost':max(costs) if all(c is not None for c in costs) else None,
              'scope':'Declared simultaneous premise failures; fixed original edges; hypothetical acquisitions; no probabilities or adaptive policy',
              'provenance_authenticated':False,'semantic_gaps_validated':False,'obligations_completed':False,
              'evidence_changed':False,'promotion_authorized':False,'spending_authorized':False,
              'execution_authorized':False,'release_disposition':'HOLD','human_review_required':True}
    packet = {'report':report,'sha256':fingerprint(report)}
    if len(json.dumps(packet,separators=(',',':'),sort_keys=True,allow_nan=False).encode())+1>io.MAX_BYTES:
        raise ValueError('Report exceeds replay byte limit')
    return packet


def replay(request,submitted,root):
    if not strict_equal(submitted,analyze(request,root)):
        raise ValueError('Adversarial report mismatch')
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('request',type=Path)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--report',type=Path)
    a = p.parse_args()
    try:
        request = io.read(a.request)
        if a.report is None:
            print(json.dumps(analyze(request,a.root),sort_keys=True,separators=(',',':'),allow_nan=False))
        else:
            replay(request,io.read(a.report),a.root)
            print('REPLAY_PASS (advisory only; release HOLD)')
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:
        p.exit(1,'ADVERSARIAL_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
