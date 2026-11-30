"""Bounded minimax research policies with adversarial binary observation errors."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

from tga_core import fingerprint, strict_equal
from tools import tga_adversarial as adversarial, tga_policy as ideal, tga_prospective as io

MAX_STATES = 100000


def solve(actions, success, worlds, budget, error_limit):
    """All actions have one binary observation; first actions are acquisitions."""
    na = sum(a[1]=='acquire' for a in actions)
    amask = (1<<na)-1
    full = (1<<worlds)-1
    costs = [0]*(1<<len(actions))
    for mask in range(1,len(costs)):
        bit = mask & -mask
        costs[mask] = costs[mask^bit]+actions[bit.bit_length()-1][2]
    # Disjoint bitsets indexed by the number of errors in the history.
    initial = (full,)+(0,)*error_limit
    visited = 0

    def split(belief, observed, yes):
        correct = observed if yes else full^observed
        wrong = full^correct
        return tuple((v&correct)|((belief[i-1]&wrong) if i else 0) for i,v in enumerate(belief))

    @lru_cache(None)
    def value(used,belief):
        nonlocal visited
        visited += 1
        if visited>MAX_STATES:
            raise ValueError('Uncertain policy state limit exceeded')
        if all(not (v&~success[used&amask]) for v in belief):
            return 0,None
        best = (None,None)
        for j,(_,_,cost,observed) in enumerate(actions):
            bit = 1<<j
            if used&bit or costs[used]+cost>budget:
                continue
            children = [split(belief,observed,yes) for yes in (False,True)]
            vals = [value(used|bit,b)[0] for b in children if any(b)]
            if any(v is None for v in vals):
                continue
            candidate = cost+max(vals)
            if best[0] is None or candidate<best[0]:
                best = candidate,j
        return best

    optimum,_ = value(0,initial)
    def tree(used,belief):
        v,j = value(used,belief)
        row = {'scenarios_by_errors':[[i for i in range(worlds) if mask>>i&1] for mask in belief],
               'spent':costs[used],'worst_remaining_cost':v}
        if j is None:
            return dict(row,terminal='JOINT_CONDITION_MET')
        name,kind,cost,observed = actions[j]
        row.update(action=name,kind=kind,cost=cost,branches={})
        for label,yes in (('withheld',False),('not_withheld',True)):
            b = split(belief,observed,yes)
            if any(b):
                row['branches'][label] = tree(used|1<<j,b)
        return row

    policy = tree(0,initial) if optimum is not None else None
    checked = 0
    worst = None
    if policy is not None:
        indices = {a[0]:j for j,a in enumerate(actions)}
        # Traverse every allowed observation path for each true world,
        # without relying on the dynamic program's belief transitions.
        def verify(node,world,used,errors,spent):
            nonlocal checked,worst
            if world not in node['scenarios_by_errors'][errors] or node['spent']!=spent or spent>budget:
                raise ValueError('Uncertain policy path mismatch')
            if 'action' not in node:
                if not success[used&amask]>>world&1:
                    raise ValueError('Uncertain policy terminal failure')
                checked += 1
                worst = spent if worst is None else max(worst,spent)
                return
            j = indices[node['action']]
            if used>>j&1:
                raise ValueError('Repeated policy action')
            truth = bool(actions[j][3]>>world&1)
            for label,yes in (('withheld',False),('not_withheld',True)):
                e = errors+int(yes!=truth)
                if e<=error_limit:
                    verify(node['branches'][label],world,used|1<<j,e,spent+actions[j][2])
        for world in range(worlds):
            verify(policy,world,0,0,0)
        if worst!=optimum:
            raise ValueError('Uncertain policy worst cost mismatch')
    return {'worst_cost':optimum,'tree':policy,'terminal_paths_checked':checked,'states_evaluated':visited}


def analyze(request,root):
    io.keys(request,'adversarial probes error_limit')
    if not io.integer(request['error_limit'],0,2) or len(json.dumps(request,allow_nan=False).encode())>io.MAX_BYTES:
        raise ValueError('Invalid error limit or request size')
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
    worlds = len(losses)
    full = (1<<worlds)-1
    success = {sum(1<<ids.index(k) for k in row['candidates']):full ^ sum(1<<i for i in row['failed_scenarios']) for row in b['plans']}
    if set(success)!=set(range(1<<len(ids))):
        raise ValueError('Incomplete baseline plan table')
    exact = ideal.solve(actions,success,worlds,budget)['worst_cost']
    curves = [solve(actions,success,worlds,budget,e) for e in range(request['error_limit']+1)]
    fixed = b['robust_joint']['minimum_cost']
    lower = b['perfect_foreknowledge_worst_cost']
    values = [r['worst_cost'] for r in curves]
    if values[0]!=exact or any((a is None and c is not None) or (a is not None and c is not None and c<a) for a,c in zip(values,values[1:])):
        raise ValueError('Observation monotonicity mismatch')
    if any((fixed is not None and (v is None or v>fixed)) or (v is not None and (lower is None or v<lower)) for v in values):
        raise ValueError('Policy comparison bound violated')
    report = {'schema':'tga-uncertain/1','request_sha256':fingerprint(request),'baseline_sha256':base['sha256'],
              'remaining_budget':budget,'scenarios':b['scenarios'],'current_goal_supported':b['current_goal_supported'],
              'fixed_worst_cost':fixed,'perfect_foreknowledge_lower_bound':lower,'ideal_worst_cost':exact,
              'sensitivity':[{'error_limit':e,'worst_cost':v,'states_evaluated':r['states_evaluated']} for e,(v,r) in enumerate(zip(values,curves))],
              'robust_policy':curves[-1],'status':'REVIEW_POLICY' if values[-1] is not None else 'NO_FEASIBLE_POLICY',
              'scope':'Static declared worlds, bounded adversarial flips of all binary observations; no actual probe or acquisition',
              'provenance_authenticated':False,'obligations_completed':False,'evidence_changed':False,
              'spending_authorized':False,'promotion_authorized':False,'execution_authorized':False,
              'release_disposition':'HOLD','human_review_required':True}
    packet = {'report':report,'sha256':fingerprint(report)}
    if len(json.dumps(packet,separators=(',',':'),sort_keys=True,allow_nan=False).encode())+1>io.MAX_BYTES:
        raise ValueError('Report exceeds replay byte limit')
    return packet


def replay(request,submitted,root):
    if not strict_equal(submitted,analyze(request,root)):
        raise ValueError('Uncertain policy report mismatch')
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
        p.exit(1,'UNCERTAIN_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
