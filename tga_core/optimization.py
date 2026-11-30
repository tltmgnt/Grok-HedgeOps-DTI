"""Bounded, advisory resource planning for authored completion routes."""
from . import strict_equal
import hashlib
import json
import re

RESOURCES = ('cost_microunits', 'minutes', 'calls')


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def _vector(value):
    if not isinstance(value, dict) or set(value) != set(RESOURCES):
        raise ValueError('Expected exactly the three resource units')
    if any(type(v) is not int or not 0 <= v <= 10**12 for v in value.values()):
        raise ValueError('Resource estimates must be bounded nonnegative integers')
    return value


def _ids(items):
    if not isinstance(items, list) or len(items) > 64 or any(
            not isinstance(x, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}', x) for x in items):
        raise ValueError('Invalid task identifiers')
    if len(set(items)) != len(items):
        raise ValueError('Duplicate task identifier')
    return set(items)


def plan(routes, tasks, mandatory, budget, used, reserve):
    """Exact Pareto frontier over supplied routes plus every mandatory task.

    Additive, sequential upper-bound estimates are caller-supplied, not actual
    spend or completion probabilities. No work, spending or gate closure occurs.
    """
    if not isinstance(routes, list) or not 1 <= len(routes) <= 256:
        raise ValueError('Expected 1–256 completion routes')
    required = _ids(mandatory)
    sets = {tuple(sorted(_ids(route) | required)) for route in routes}
    all_ids = set().union(*(set(route) for route in sets))
    if not isinstance(tasks, dict) or set(tasks) != all_ids or len(tasks) > 64:
        raise ValueError('Require estimates for exactly the modeled tasks')
    for estimate in tasks.values():
        _vector(estimate)
    for vector in (budget, used, reserve):
        _vector(vector)
    remaining = {k: budget[k] - used[k] - reserve[k] for k in RESOURCES}
    if any(v < 0 for v in remaining.values()):
        raise ValueError('Budget already exceeded including reserve')
    rows = []
    for route in sorted(sets):
        totals = {k: sum(tasks[x][k] for x in route) for k in RESOURCES}
        excess = {k: max(0, totals[k] - remaining[k]) for k in RESOURCES}
        rows.append({'tasks': list(route), 'totals': totals, 'excess': excess,
                     'within_budget': not any(excess.values())})
    feasible = [r for r in rows if r['within_budget']]

    def dominates(a, b):
        return (all(a['totals'][k] <= b['totals'][k] for k in RESOURCES)
                and any(a['totals'][k] < b['totals'][k] for k in RESOURCES))

    frontier = [r for r in feasible if not any(dominates(other, r) for other in feasible)]
    common = sorted(set.intersection(*(set(r['tasks']) for r in feasible))) if feasible else []
    priority = [{'task': x, 'mandatory': x in required,
                 'feasible_route_coverage': sum(x in r['tasks'] for r in feasible),
                 'frontier_route_coverage': sum(x in r['tasks'] for r in frontier),
                 'estimate': tasks[x]} for x in sorted(all_ids)]
    priority.sort(key=lambda p: (not p['mandatory'], -p['frontier_route_coverage'],
                                 -p['feasible_route_coverage'],
                                 *(p['estimate'][k] for k in RESOURCES), p['task']))
    data = {'schema': 'tga-resource-plan/1', 'status': 'REVIEW_CANDIDATES' if feasible else 'NO_FEASIBLE_PLAN',
            'input_sha256': _digest([routes, tasks, mandatory, budget, used, reserve]),
            'remaining': remaining, 'mandatory': sorted(required), 'routes': rows,
            'pareto_frontier': frontier, 'common_feasible_tasks': common,
            'task_review_order': priority, 'spending_authorized': False,
            'execution_authorized': False, 'promotion_authorized': False,
            'human_review_required': True}
    return {'report': data, 'sha256': _digest(data)}


def replay(routes, tasks, mandatory, budget, used, reserve, submitted):
    if not strict_equal(submitted, plan(routes, tasks, mandatory, budget, used, reserve)):
        raise ValueError('Resource report mismatch')
    return True


def plan_native(model, asof, engine, tasks, mandatory, budget, used, reserve):
    """Recompute native MathOS exact completion sets through Cycle 9 adapter."""
    from . import analyze
    native = analyze(model, asof, engine)
    packet = native['report']['native']['packet']
    if packet.get('finite_oracle', {}).get('status') != 'PASS':
        raise ValueError('Native finite oracle required')
    result = plan(packet['minimal_completion_sets'], tasks, mandatory, budget, used, reserve)
    data = {'native': native, 'plan': result, 'execution_authorized': False,
            'spending_authorized': False, 'human_review_required': True}
    return {'report': data, 'sha256': _digest(data)}
