"""Bounded advisory adaptive research planning over an authored joint distribution."""
from functools import lru_cache
from math import log2
import re

from . import fingerprint, strict_equal

EPS = 1e-12


def _name(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,39}', value)


def _integer(value, low=0):
    return type(value) is int and low <= value <= 10**6


def analyze(model):
    """Optimize expected target entropy reduction less cost penalty, depth 1 or 2.

    Worlds explicitly encode correlated observations. Neither probabilities nor
    costs are inferred or verified. No acquisition, evidence promotion or spend.
    """
    keys = {'schema', 'worlds', 'actions', 'observations', 'budget', 'used',
            'reserve', 'penalty_millibits_per_unit', 'horizon'}
    if not isinstance(model, dict) or set(model) != keys or model['schema'] != 'tga-information/1':
        raise ValueError('Invalid information model')
    actions, worlds, observed = (model[k] for k in ('actions', 'worlds', 'observations'))
    if not isinstance(actions, dict) or not 1 <= len(actions) <= 8 or any(
            not _name(k) or not _integer(v, 1) for k, v in actions.items()):
        raise ValueError('Invalid action or cost')
    if not isinstance(worlds, list) or not 1 <= len(worlds) <= 64:
        raise ValueError('Expected 1–64 worlds')
    if any(not _integer(model[k]) for k in ('budget', 'used', 'reserve', 'penalty_millibits_per_unit')) or type(model['horizon']) is not int or model['horizon'] not in (1, 2):
        raise ValueError('Invalid budget, penalty or horizon')
    remaining = model['budget'] - model['used'] - model['reserve']
    if remaining < 0:
        raise ValueError('Budget exceeded including reserve')
    for w in worlds:
        if not isinstance(w, dict) or set(w) != {'weight', 'target', 'outcomes'} or not _integer(w['weight'], 1) or not _name(w['target']):
            raise ValueError('Invalid world')
        if not isinstance(w['outcomes'], dict) or set(w['outcomes']) != set(actions) or any(not _name(v) for v in w['outcomes'].values()):
            raise ValueError('Invalid world outcomes')
    if len({w['target'] for w in worlds}) > 8 or any(len({w['outcomes'][a] for w in worlds}) > 4 for a in actions):
        raise ValueError('Category budget exceeded')
    if not isinstance(observed, dict) or not observed.keys() <= actions.keys() or any(not _name(v) for v in observed.values()):
        raise ValueError('Invalid observations')
    active = tuple(i for i, w in enumerate(worlds) if all(w['outcomes'][a] == v for a, v in observed.items()))
    if not active:
        raise ValueError('Observations have zero modeled probability')
    available = tuple(sorted(set(actions) - set(observed)))
    penalty = model['penalty_millibits_per_unit'] / 1000

    def mass(ids):
        return sum(worlds[i]['weight'] for i in ids)

    @lru_cache(None)
    def entropy(ids):
        counts = {}
        for i in ids:
            w = worlds[i]
            counts[w['target']] = counts.get(w['target'], 0) + w['weight']
        total = mass(ids)
        return -sum((c/total)*log2(c/total) for c in counts.values()) if len(counts) > 1 else 0.0

    @lru_cache(None)
    def solve(ids, todo, budget, depth):
        rows = []
        best = {'action': None, 'net_bits': 0.0, 'expected_gain_bits': 0.0,
                'expected_cost': 0.0, 'branches': {}}
        if not depth:
            return best, rows
        for a in todo:
            cost = actions[a]
            if cost > budget:
                continue
            groups = {}
            for i in ids:
                groups.setdefault(worlds[i]['outcomes'][a], []).append(i)
            future = tuple(x for x in todo if x != a)
            gain, expected_cost, immediate, branches = 0.0, float(cost), 0.0, {}
            for outcome, members in sorted(groups.items()):
                subset = tuple(members)
                p = mass(subset)/mass(ids)
                child, _ = solve(subset, future, budget-cost, depth-1)
                immediate += p*(entropy(ids)-entropy(subset))
                gain += p*(entropy(ids)-entropy(subset)+child['expected_gain_bits'])
                expected_cost += p*child['expected_cost']
                branches[outcome] = {'probability': p, 'next': child}
            net = gain - penalty*expected_cost
            row = {'action': a, 'immediate_gain_bits': immediate, 'net_bits': net,
                   'expected_gain_bits': gain, 'expected_cost': expected_cost, 'branches': branches}
            rows.append(row)
            if net > best['net_bits'] + EPS or (best['action'] is not None and abs(net-best['net_bits']) <= EPS and expected_cost < best['expected_cost'] - EPS):
                best = row
        return best, rows

    best, rows = solve(active, available, remaining, model['horizon'])
    report = {'schema': 'tga-information-report/1', 'model_sha256': fingerprint(model),
              'remaining_budget': remaining, 'conditional_entropy_bits': entropy(active),
              'status': 'REVIEW_CANDIDATE' if best['action'] is not None else 'STOP_OPTIONAL_RESEARCH',
              'policy': best, 'candidates': rows, 'mandatory_obligations_waived': False,
              'probabilities_validated': False, 'spending_authorized': False,
              'execution_authorized': False, 'human_review_required': True}
    return {'report': report, 'sha256': fingerprint(report)}


def replay(model, report):
    if not strict_equal(report, analyze(model)):
        raise ValueError('Information report mismatch')
    return True
