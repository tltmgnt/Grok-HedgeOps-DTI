"""Declared-cluster sensitivity, capped learning and paired score uncertainty."""
from copy import deepcopy
from math import log
from random import Random

from . import fingerprint, strict_equal, timestamp
from .calibration import analyze as calibrate, _id

BOOTSTRAPS = 1000
MIN_CLUSTERS = 10
SEED = 2501


def analyze(model, groups):
    """Use at most one adjudication per declared cluster for learning.

    Cluster identity and between-cluster independence are not authenticated.
    Bootstrap intervals are descriptive conditional on exchangeable clusters.
    """
    naive = calibrate(model)['report']
    records = {r['id']: r for r in model['records']}
    if not isinstance(groups, dict) or set(groups) != set(records) or any(not _id(g) for g in groups.values()):
        raise ValueError('Require one declared cluster for every forecast')
    first = {}
    for r in sorted((r for r in records.values() if r['outcome'] is not None),
                    key=lambda r: (timestamp(r['known_at']), r['id'])):
        first.setdefault(groups[r['id']], r)
    selected = {r['id'] for r in first.values()}
    capped_model = deepcopy(model)
    for r in capped_model['records']:
        if r['id'] not in selected:
            r['outcome'] = r['known_at'] = None
    capped = calibrate(capped_model)['report']
    naive_by_id = {r['id']: r for r in naive['predictions']}
    capped_by_id = {r['id']: r for r in capped['predictions']}
    cells = {}
    excluded = 0
    for ident, r in sorted(records.items()):
        if r['outcome'] is None:
            continue
        group = groups[ident]
        if timestamp(r['forecast_at']) >= timestamp(first[group]['known_at']):
            excluded += 1
            continue
        y = r['outcome']
        p = capped_by_id[ident]
        row = {}
        for name, prob in [('capped', p['adaptive_probability']), ('fixed', p['fixed_probability']),
                           ('naive', naive_by_id[ident]['adaptive_probability'])]:
            row[name+'_brier'] = (prob-y)**2
            row[name+'_log_loss'] = -log(prob if y else 1-prob)
        cells.setdefault(group, []).append(row)
    means = []
    for group, rows in sorted(cells.items()):
        scores = {k: sum(r[k] for r in rows)/len(rows) for k in rows[0]}
        means.append({'group': group, 'n': len(rows), 'scores': scores})
    n = sum(r['n'] for r in means)
    g = len(means)
    # Equal observation variance, exchangeable within-group correlation rho,
    # zero between-group correlation: sensitivity only, not an estimated ESS.
    pair_count = sum(r['n']*(r['n']-1) for r in means)
    sensitivity = [{'rho': rho, 'effective_n': n*n/(n+rho*pair_count) if n else None}
                   for rho in (0.0, .25, .5, .75, 1.0)]
    metrics = {k: sum(r['scores'][k] for r in means)/g for k in means[0]['scores']} if g else None
    interval = {'status': 'INSUFFICIENT_CLUSTERS', 'minimum_clusters': MIN_CLUSTERS}
    if g >= MIN_CLUSTERS:
        # Paired equal-cluster means, resample entire declared clusters.
        deltas = [(r['scores']['capped_brier']-r['scores']['fixed_brier'],
                   r['scores']['capped_log_loss']-r['scores']['fixed_log_loss']) for r in means]
        rng = Random(SEED)
        draws = [[], []]
        for _ in range(BOOTSTRAPS):
            sample = [deltas[rng.randrange(g)] for _ in range(g)]
            for j in range(2):
                draws[j].append(sum(x[j] for x in sample)/g)
        interval = {'status': 'CONDITIONAL_PERCENTILE', 'replicates': BOOTSTRAPS, 'seed': SEED,
                    'level': .95, 'paired_capped_minus_fixed': {
                        k: [sorted(draws[j])[24], sorted(draws[j])[974]]
                        for j, k in enumerate(('brier', 'log_loss'))}}
    report = {'schema': 'tga-dependence/1', 'input_sha256': fingerprint([model, groups]),
              'resolved_records': naive['resolved_count'], 'declared_clusters': len(set(groups.values())),
              'learning_updates': len(selected), 'selected_label_ids': sorted(selected),
              'excluded_after_cluster_label': excluded, 'evaluated_records': n,
              'evaluated_clusters': g, 'cluster_scores': means, 'equal_cluster_metrics': metrics,
              'naive_model_weights': naive['posterior_model_weights'],
              'capped_model_weights': capped['posterior_model_weights'],
              'effective_n_sensitivity': sensitivity, 'bootstrap': interval,
              'independence_verified': False, 'interval_coverage_validated': False,
              'provenance_authenticated': False, 'promotion_authorized': False,
              'execution_authorized': False, 'human_review_required': True}
    return {'report': report, 'sha256': fingerprint(report)}


def replay(model, groups, submitted):
    if not strict_equal(submitted, analyze(model, groups)):
        raise ValueError('Dependence report mismatch')
    return True
