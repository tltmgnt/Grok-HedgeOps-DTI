"""Finite observation-dependent robust research policies; no execution authority."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

from tga_core import fingerprint, strict_equal
from tools import tga_adversarial as adversarial, tga_prospective as io

MAX_STATES = 100000


def solve(actions, success, worlds, budget):
    """Actions: (id, kind, cost, observation mask); acquisitions precede probes."""
    na = sum(a[1]=='acquire' for a in actions)
    acquisition_mask = (1<<na)-1
    full = (1<<worlds)-1
    costs = [0]*(1<<len(actions))
    for mask in range(1,len(costs)):
        bit = mask & -mask
        costs[mask] = costs[mask^bit]+actions[bit.bit_length()-1][2]
    visited = 0

    @lru_cache(None)
    def value(used, belief):
        nonlocal visited
        visited += 1
        if visited>MAX_STATES:
            raise ValueError('Policy search state limit exceeded')
        if belief & ~success[used & acquisition_mask]==0:
            return 0,None
        best = (None,None)
        for j,(_,kind,cost,observed) in enumerate(actions):
            bit = 1<<j
            if used & bit or costs[used]+cost>budget:
                continue
            yes,no = belief&observed,belief&~observed
            if kind=='probe' and (not yes or not no):
                continue
            children = [value(used|bit,b)[0] for b in (no,yes) if b]
            if any(v is None for v in children):
                continue
            candidate = cost+max(children)
            if best[0] is None or candidate<best[0]:
                best = candidate,j
        return best

    optimum,_ = value(0,full)
    def tree(used,belief):
        v,j = value(used,belief)
        row = {'possible_scenarios':[i for i in range(worlds) if belief>>i&1],
               'spent':costs[used],'worst_remaining_cost':v}
        if j is None:
            return dict(row,terminal='JOINT_CONDITION_MET')
        name,kind,cost,observed = actions[j]
        row.update(action=name,kind=kind,cost=cost,branches={})
        for label,b in (('withheld',belief&~observed),('not_withheld',belief&observed)):
            if b:
                row['branches'][label]=tree(used|1<<j,b)
        return row
    policy = tree(0,full) if optimum is not None else None
    # Independently walk the returned policy in each declared world.
    paths = []
    if policy is not None:
        indices = {a[0]:j for j,a in enumerate(actions)}
        for i in range(worlds):
            node,used,path = policy,0,[]
            while 'action' in node:
                j = indices[node['action']]
                if used>>j&1 or i not in node['possible_scenarios']:
                    raise ValueError('Invalid policy path')
                used |= 1<<j
                outcome = 'not_withheld' if actions[j][3]>>i&1 else 'withheld'
                path.append({'action':node['action'],'observation':outcome})
                node = node['branches'][outcome]
            if not (success[used & acquisition_mask]>>i&1) or costs[used]>budget or node['spent']!=costs[used] or i not in node['possible_scenarios']:
                raise ValueError('Policy terminal verification failed')
            paths.append({'scenario':i,'actions':path,'cost':costs[used]})
        if max(p['cost'] for p in paths)!=optimum:
            raise ValueError('Policy worst cost mismatch')
    return {'worst_cost':optimum,'tree':policy,'scenario_paths':paths,'states_evaluated':visited}


def analyze(request,root):
    io.keys(request,'adversarial probes')
    if len(json.dumps(request,allow_nan=False).encode())>io.MAX_BYTES:
        raise ValueError('Request exceeds size limit')
    q = request['adversarial']
    base = adversarial.analyze(q,root)
    b = base['report']
    topology = q['review']['topology']
    budget = topology['budget']-topology['used']-topology['reserve']
    candidates = sorted(topology['candidates'],key=lambda c:c['id'])
    ids = [c['id'] for c in candidates]
    losses = [set(s['withheld']) for s in b['scenarios']]
    def observed(premise):
        return sum(1<<i for i,lost in enumerate(losses) if premise not in lost)
    actions = [(c['id'],'acquire',c['cost'],observed(q['review']['obligations'][c['obligation']]['premise'])) for c in candidates]
    probes = request['probes']
    if not isinstance(probes,dict) or len(probes)>4:
        raise ValueError('Expected at most four declared probes')
    for name,p in sorted(probes.items()):
        io.keys(p,'premise cost')
        if not io.ident(name) or name in ids or not io.ident(p['premise']) or p['premise'] not in q['domains'] or not io.integer(p['cost'],1,10**9):
            raise ValueError('Invalid probe declaration')
        actions.append((name,'probe',p['cost'],observed(p['premise'])))
    full = (1<<len(losses))-1
    success = {sum(1<<ids.index(k) for k in row['candidates']):full ^ sum(1<<i for i in row['failed_scenarios']) for row in b['plans']}
    if set(success)!=set(range(1<<len(ids))):
        raise ValueError('Incomplete baseline plan table')
    acquisition_only = solve(actions[:len(ids)],success,len(losses),budget)
    adaptive = solve(actions,success,len(losses),budget)
    lower,fixed = b['perfect_foreknowledge_worst_cost'],b['robust_joint']['minimum_cost']
    a,v = acquisition_only['worst_cost'],adaptive['worst_cost']
    if (fixed is not None and (a is None or a>fixed)) or (a is not None and (v is None or v>a)) or (v is not None and (lower is None or v<lower)):
        raise ValueError('Policy comparison bound violated')
    report = {'schema':'tga-policy/1','request_sha256':fingerprint(request),'baseline_sha256':base['sha256'],
              'remaining_budget':budget,'scenarios':b['scenarios'],'current_goal_supported':b['current_goal_supported'],
              'fixed_worst_cost':fixed,'perfect_foreknowledge_lower_bound':lower,
              'acquisition_only':acquisition_only,'adaptive':adaptive,
              'status':'REVIEW_POLICY' if v is not None else 'NO_FEASIBLE_POLICY',
              'scope':'Static declared worlds; ideal deterministic withholding observations; no actual evidence acquisition or observation',
              'provenance_authenticated':False,'obligations_completed':False,'evidence_changed':False,
              'spending_authorized':False,'promotion_authorized':False,'execution_authorized':False,
              'release_disposition':'HOLD','human_review_required':True}
    packet = {'report':report,'sha256':fingerprint(report)}
    if len(json.dumps(packet,separators=(',',':'),sort_keys=True,allow_nan=False).encode())+1>io.MAX_BYTES:
        raise ValueError('Report exceeds replay byte limit')
    return packet


def replay(request,submitted,root):
    if not strict_equal(submitted,analyze(request,root)):
        raise ValueError('Policy report mismatch')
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
        p.exit(1,'POLICY_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
