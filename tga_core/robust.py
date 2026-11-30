"""Bounded maximin optional research policies over competing joint models."""
from itertools import product
import re

from . import fingerprint, strict_equal
from .information import analyze as information, EPS


def analyze(models):
    """One shared nonanticipating policy, not model-specific future choices."""
    if not isinstance(models, dict) or not 1 <= len(models) <= 8 or any(
            not isinstance(k, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,39}', k)
            for k in models):
        raise ValueError('Expected 1–8 named scenario models')
    names = sorted(models)
    individual, first_rows = {}, {}
    contract = None
    for name in names:
        model = models[name]
        individual[name] = information(model)['report']
        current = {k: v for k, v in model.items() if k != 'worlds'}
        if contract is None:
            contract = current
        elif not strict_equal(current, contract):
            raise ValueError('Scenarios must share action, observation and budget contracts')
        first_rows[name] = {r['action']: r for r in information(dict(model, horizon=1))['report']['candidates']}
    actions = contract['actions']
    remaining = individual[names[0]]['remaining_budget']
    depth = contract['horizon']
    penalty = contract['penalty_millibits_per_unit']/1000
    available = sorted(first_rows[names[0]])

    def candidate(action, branches, values):
        scores = {n: {'gain_bits': g, 'expected_cost': c, 'net_bits': g-penalty*c}
                  for n, (g, c) in zip(names, values)}
        return {'action': action, 'second_actions': branches, 'scenario_values': scores,
                'worst_net_bits': min(s['net_bits'] for s in scores.values()),
                'worst_expected_cost': max(s['expected_cost'] for s in scores.values())}

    best = candidate(None, {}, [(0.0, 0.0)]*len(names))
    evaluated = 1
    for a in available:
        outcomes = sorted({o for n in names for o in first_rows[n][a]['branches']})
        if len(outcomes) > 4:
            raise ValueError('Joint scenario outcome budget exceeded')
        choices = [None] + ([b for b in available if b != a and actions[a]+actions[b] <= remaining] if depth == 2 else [])
        # Conditional one-step values for each scenario and observable history.
        future = {}
        for n in names:
            for o, branch in first_rows[n][a]['branches'].items():
                m = models[n]
                conditional = dict(m, horizon=1, used=m['used']+actions[a],
                                   observations=dict(m['observations'], **{a: o}))
                rows = information(conditional)['report']['candidates'] if depth == 2 else []
                future[n, o] = (branch['probability'], {r['action']: r['immediate_gain_bits'] for r in rows})
        for policy in product(choices, repeat=len(outcomes)):
            evaluated += 1
            mapping = dict(zip(outcomes, policy))
            values = []
            for n in names:
                gain, cost = first_rows[n][a]['immediate_gain_bits'], float(actions[a])
                for o, b in mapping.items():
                    if b is not None and (n, o) in future:
                        p, gains = future[n, o]
                        gain += p*gains[b]
                        cost += p*actions[b]
                values.append((gain, cost))
            row = candidate(a, mapping, values)
            if row['worst_net_bits'] > best['worst_net_bits'] + EPS or (
                    best['action'] is not None and abs(row['worst_net_bits']-best['worst_net_bits']) <= EPS
                    and row['worst_expected_cost'] < best['worst_expected_cost']-EPS):
                best = row
    preferences = {n: individual[n]['policy']['action'] for n in names}
    report = {'schema': 'tga-robust/1', 'models_sha256': fingerprint(models),
              'remaining_budget': remaining, 'policies_evaluated': evaluated,
              'policy': best, 'individual_first_actions': preferences,
              'individual_first_action_disagreement': len(set(preferences.values())) > 1,
              'individual_optimal_net_bits': {n: individual[n]['policy']['net_bits'] for n in names},
              'status': 'REVIEW_CANDIDATE' if best['action'] is not None else 'STOP_OPTIONAL_RESEARCH',
              'scope': 'Maximin expected entropy reduction minus cost over supplied scenarios only',
              'probabilities_validated': False, 'mandatory_obligations_waived': False,
              'spending_authorized': False, 'execution_authorized': False, 'human_review_required': True}
    return {'report': report, 'sha256': fingerprint(report)}


def replay(models, submitted):
    if not strict_equal(submitted, analyze(models)):
        raise ValueError('Robust report mismatch')
    return True
