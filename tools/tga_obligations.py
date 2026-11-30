"""Join hypothetical graph repairs to declared, TECT-checked research obligations."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from tga_core import fingerprint, provenance, strict_equal
from tga_core.dynamic import _states
from tools import tga_localize as localize, tga_prospective as io


def analyze(request, root):
    io.keys(request, 'topology review obligations')
    if len(json.dumps(request,allow_nan=False).encode())>io.MAX_BYTES:
        raise ValueError('Request exceeds size limit')
    review = request['review']
    io.keys(review,'model events register bindings asof')
    evidence = provenance.review(**review,root=Path(root).resolve(strict=True))
    er = evidence['report']
    projected = er['projection']['snapshot']['mathos_model']
    claims,goal = projected['claims'],projected['goal']
    reachable,pending = set(),[goal]
    while pending:
        key = pending.pop()
        if key not in reachable:
            reachable.add(key)
            pending.extend(d for r in claims[key]['routes'] for d in r)
    geometry = localize.analyze(request['topology'])
    g = geometry['report']
    candidates = {c['id']:c['obligation'] for c in request['topology']['candidates']}
    obligations = request['obligations']
    if not isinstance(obligations,dict) or set(obligations)!=set(candidates.values()):
        raise ValueError('Require exact candidate obligation coverage')
    register = {c['id']:c for c in review['register']['claims']}
    tasks = {}
    for key,o in sorted(obligations.items()):
        io.keys(o,'premise claim_id claim_version scope acceptance falsifier')
        if not io.ident(o['premise']) or o['premise'] not in reachable or claims[o['premise']]['state']=='derived':
            raise ValueError('Obligation must target a reachable premise')
        if not io.ident(o['claim_id']) or not io.integer(o['claim_version'],1,10**9) or any(not isinstance(o[k],str) or not 1<=len(o[k].strip())<=500 for k in ('scope','acceptance','falsifier')):
            raise ValueError('Invalid obligation declaration')
        c = register.get(o['claim_id'])
        if c is None or c['version']!=o['claim_version'] or c['scope']!=o['scope']:
            raise ValueError('Obligation register version or scope mismatch')
        binding = review['bindings'].get(o['premise'])
        if o['premise'] in review['model']['evidence'] and (binding is None or any(binding[k]!=o[k] for k in ('claim_id','claim_version','scope'))):
            raise ValueError('Existing evidence requires matching premise binding')
        tasks[key] = dict(o, currently_projected_available=claims[o['premise']]['state']=='established_external',
                          blockers=er['blockers'].get(o['premise'],[]))
    # Do not let a premise map to several distinct register claim identities.
    identities = {}
    for o in tasks.values():
        identity = (o['claim_id'],o['claim_version'],o['scope'])
        if identities.setdefault(o['premise'],identity)!=identity:
            raise ValueError('Conflicting obligation bindings for premise')
    actual,_ = _states(claims)
    rows = []
    for plan in g['plans']:
        selected = sorted({candidates[k] for k in plan['candidates']})
        assumed = sorted({tasks[k]['premise'] for k in selected if not tasks[k]['currently_projected_available']})
        hypothetical = deepcopy(claims)
        for key in assumed:
            hypothetical[key]['state'] = 'established_external'
        states,_ = _states(hypothetical)
        rows.append(dict(plan, obligations=selected, assumed_future_premises=assumed,
                         hypothetical_goal_supported=states[goal],
                         newly_supported_claims=sorted(k for k in states if states[k] and not actual[k])))
    def best(predicate):
        feasible = [r for r in rows if r['within_budget'] and predicate(r)]
        cost = min((r['cost'] for r in feasible),default=None)
        return {'minimum_cost':cost,'plans':[r['candidates'] for r in feasible if r['cost']==cost]}
    report = {'schema':'tga-obligations/1','request_sha256':fingerprint(request),
              'evidence':evidence,'geometry':geometry,'obligations':tasks,'plans':rows,
              'current_goal_supported':actual[goal],
              'semantic_only':best(lambda r:r['hypothetical_goal_supported']),
              'joint':best(lambda r:r['hypothetical_goal_supported'] and r['target_h1_dimension']==0),
              'scope':'Declared bindings and conditional Boolean availability; no claim equivalence or future evidence validity established',
              'provenance_authenticated':False,'semantic_gaps_validated':False,'obligations_completed':False,
              'evidence_changed':False,'promotion_authorized':False,'spending_authorized':False,
              'execution_authorized':False,'release_disposition':'HOLD','human_review_required':True}
    packet = {'report':report,'sha256':fingerprint(report)}
    if len(json.dumps(packet,sort_keys=True,indent=2,allow_nan=False).encode())+1>io.MAX_BYTES:
        raise ValueError('Report exceeds replay byte limit')
    return packet


def replay(request,submitted,root):
    if not strict_equal(submitted,analyze(request,root)):
        raise ValueError('Obligation report mismatch')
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
            print(json.dumps(analyze(request,a.root),sort_keys=True,indent=2,allow_nan=False))
        else:
            replay(request,io.read(a.report),a.root)
            print('REPLAY_PASS (advisory only; release HOLD)')
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:
        p.exit(1,'OBLIGATION_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
