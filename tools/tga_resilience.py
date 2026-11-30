"""Exact bounded resilience planning over declared failure domains; advisory only."""
import argparse
from itertools import combinations
from pathlib import Path
import re

from tga_core import fingerprint, strict_equal
from tools import tga_review as io


def subsets(items, limit):
    for n in range(limit + 1):
        yield from combinations(sorted(items), n)


def integer(value, minimum=0):
    return type(value) is int and minimum <= value <= 10**9


def analyze(request, root=None):
    keys = {'review', 'domains', 'improvements', 'failure_limit', 'budget', 'used', 'reserve'}
    if not isinstance(request, dict) or set(request) != keys or len(io.canonical(request)) > io.MAX_INPUT:
        raise ValueError('Invalid bounded resilience request')
    review = request['review']
    if not isinstance(review, dict) or review.get('mode') not in ('metadata', 'tect') or review.get('resources', False) is not None:
        raise ValueError('Require projected review with resources null')
    if any(not integer(request[k]) for k in ('budget', 'used', 'reserve')) or type(request['failure_limit']) is not int or request['failure_limit'] not in (1, 2):
        raise ValueError('Invalid budget or failure limit')
    remaining = request['budget'] - request['used'] - request['reserve']
    if remaining < 0:
        raise ValueError('Budget exceeded including reserve')
    baseline = io.run(review, root)
    result = baseline['report']['result']
    snap = (result['evidence']['report']['projection']['snapshot'] if review['mode'] == 'tect'
            else result['evidence']['snapshot']['projection']['snapshot'])
    graph = snap['mathos_model']
    claims, goal = graph['claims'], graph['goal']
    active = {k for k,v in claims.items() if v['state'] == 'established_external'}
    costs, domains = request['improvements'], request['domains']
    if not isinstance(costs, dict) or len(costs) > 8 or any(k not in claims or claims[k]['state'] != 'open' or not integer(v, 1) for k,v in costs.items()):
        raise ValueError('Improvements require at most eight open premises with positive costs')
    if not isinstance(domains, dict) or set(domains) != active | set(costs):
        raise ValueError('Declare failure domains for every active and proposed premise')
    for names in domains.values():
        if not isinstance(names, list) or not 1 <= len(names) <= 8 or any(not isinstance(n, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,39}', n) for n in names) or len(set(names)) != len(names):
            raise ValueError('Invalid failure domains')
    all_domains = set().union(*map(set, domains.values()))
    if len(all_domains) > 8:
        raise ValueError('At most eight declared failure domains')
    failures = list(subsets(all_domains, request['failure_limit']))
    # Availability of an acquired premise is hypothetical, and any one of its
    # declared domain failures removes it. Unselected open premises stay open.
    def supported(available):
        cache = {}
        def visit(k):
            if k not in cache:
                cache[k] = k in available or any(all(visit(d) for d in route) for route in claims[k]['routes'])
            return cache[k]
        return visit(goal)

    disabled = [{k for k,v in domains.items() if set(v).intersection(f)} for f in failures]
    rows, baseline_rows, cuts = [], [], []
    for plan in subsets(costs, len(costs)):
        cost = sum(costs[k] for k in plan)
        available = active | set(plan)
        outcomes = [supported(available - lost) for lost in disabled]
        failed = sum(not x for x in outcomes)
        rows.append({'improvements': list(plan), 'cost': cost, 'within_budget': cost <= remaining,
                     'goal_supported_without_failure': outcomes[0], 'failed_scenarios': failed,
                     'survives_all_modeled_failures': failed == 0})
        if not plan:
            for f, lost, ok in zip(failures, disabled, outcomes):
                baseline_rows.append({'failed_domains': list(f), 'withheld_active_premises': sorted(active & lost), 'goal_supported': ok})
                if outcomes[0] and not ok and not any(set(c) <= set(f) for c in cuts):
                    cuts.append(list(f))
    feasible = [r for r in rows if r['within_budget'] and r['survives_all_modeled_failures']]
    best_cost = min((r['cost'] for r in feasible), default=None)
    best = [r['improvements'] for r in feasible if r['cost'] == best_cost]
    report = {'schema': 'tga-resilience/1', 'request_sha256': fingerprint(request), 'baseline_sha256': baseline['sha256'],
              'goal': goal, 'domains': sorted(all_domains), 'failure_limit': request['failure_limit'],
              'scenario_count': len(failures), 'plan_count': len(rows), 'evaluations': len(rows)*len(failures),
              'remaining_budget': remaining, 'baseline_scenarios': baseline_rows,
              'minimal_disruptive_domains': cuts if baseline_rows[0]['goal_supported'] else None,
              'plans': rows, 'minimum_cost': best_cost, 'minimum_cost_plans': best,
              'status': 'REVIEW_CANDIDATES' if feasible else 'NO_FEASIBLE_RESILIENT_PLAN',
              'scope': 'Declared domain failures and hypothetical successful acquisition; no probability or causal claim',
              'mandatory_obligations_waived': False, 'independence_verified': False,
              'evidence_changed': False, 'spending_authorized': False, 'execution_authorized': False,
              'promotion_authorized': False, 'human_review_required': True, 'release_disposition': 'HOLD'}
    packet = {'report': report, 'sha256': fingerprint(report)}
    if len(io.canonical(packet)) > io.MAX_REPORT:
        raise ValueError('Resilience report exceeds size limit')
    return packet


def replay(request, submitted, root=None):
    if not strict_equal(submitted, analyze(request, root)):
        raise ValueError('Resilience report mismatch')
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('request', type=Path)
    p.add_argument('--root', type=Path)
    p.add_argument('--report', type=Path)
    args = p.parse_args()
    try:
        request = io.read_json(args.request, io.MAX_INPUT)
        if args.report is None:
            print(io.canonical(analyze(request, args.root)).decode())
        else:
            replay(request, io.read_json(args.report, io.MAX_REPORT), args.root)
            print('REPLAY_PASS (advisory only; release HOLD)')
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        p.exit(1, 'RESILIENCE_FAIL: '+str(exc)+'\n')


if __name__ == '__main__':
    main()
