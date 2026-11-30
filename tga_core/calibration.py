"""Offline prequential binary forecast diagnostics and authored-model updating."""
from math import exp, log
import re

from pea_assurance import calibration as describe
from . import fingerprint, strict_equal, timestamp

SCALE = 1000000


def _id(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}', value)


def _time(value):
    if not isinstance(value, str) or len(value) > 64:
        raise ValueError('Invalid timestamp')
    return timestamp(value)


def _weights(logs):
    peak = max(logs.values())
    relative = {k: exp(v-peak) for k, v in logs.items()}
    total = sum(relative.values())
    return {k: v/total for k, v in relative.items()}


def _metrics(probabilities, outcomes, bins):
    result = describe(probabilities, outcomes, bins)
    result['log_loss_nats'] = (-sum(log(p if y else 1-p) for p, y in zip(probabilities, outcomes))
                               / len(outcomes) if outcomes else None)
    return result


def analyze(model):
    """Evaluate fixed forecast streams with strictly prior available labels.

    Posterior weights assume the supplied sequential likelihoods are valid;
    the calculation cannot establish provenance, independence or calibration.
    """
    if not isinstance(model, dict) or set(model) != {'schema', 'scope', 'asof', 'priors', 'bins', 'records'} or model['schema'] != 'tga-calibration/1':
        raise ValueError('Invalid calibration model')
    if not _id(model['scope']) or type(model['bins']) is not int or not 1 <= model['bins'] <= 20:
        raise ValueError('Invalid scope or bins')
    now = _time(model['asof'])
    priors, records = model['priors'], model['records']
    if not isinstance(priors, dict) or not 1 <= len(priors) <= 8 or any(not _id(k) or type(v) is not int or not 1 <= v <= SCALE for k,v in priors.items()):
        raise ValueError('Invalid prior weights')
    if not isinstance(records, list) or not 1 <= len(records) <= 512:
        raise ValueError('Expected 1–512 forecast records')
    names = sorted(priors)
    forecasts, labels, seen = [], [], set()
    for row in records:
        if not isinstance(row, dict) or set(row) != {'id', 'forecast_at', 'probabilities_ppm', 'outcome', 'known_at'} or not _id(row['id']) or row['id'] in seen:
            raise ValueError('Invalid or duplicate forecast record')
        seen.add(row['id'])
        when = _time(row['forecast_at'])
        p = row['probabilities_ppm']
        if when > now or not isinstance(p, dict) or set(p) != set(names) or any(type(v) is not int or not 1 <= v < SCALE for v in p.values()):
            raise ValueError('Invalid probability or future forecast')
        p = {k: p[k]/SCALE for k in names}
        y = row['outcome']
        if y is None:
            if row['known_at'] is not None:
                raise ValueError('Unresolved outcome must have null known_at')
        else:
            if type(y) is not int or y not in (0, 1):
                raise ValueError('Expected binary adjudication')
            known = _time(row['known_at'])
            if not when < known <= now:
                raise ValueError('Outcome must be known after forecast and by asof')
            labels.append((known, row['id'], p, y))
        forecasts.append((when, row['id'], p, y))
    forecasts.sort(key=lambda x: (x[0], x[1]))
    labels.sort(key=lambda x: (x[0], x[1]))
    logs = {k: log(priors[k]) for k in names}
    fixed = _weights(logs)
    index = 0
    def update():
        nonlocal index
        _, _, p, y = labels[index]
        for k in names:
            logs[k] += log(p[k] if y else 1-p[k])
        index += 1
    series = {k: [] for k in names}
    adaptive, baseline, outcomes, predictions = [], [], [], []
    for when, ident, p, y in forecasts:
        while index < len(labels) and labels[index][0] < when:
            update()
        weights = _weights(logs)
        mixture = sum(weights[k]*p[k] for k in names)
        static = sum(fixed[k]*p[k] for k in names)
        predictions.append({'id': ident, 'forecast_at': when.isoformat(), 'prior_labels_used': index,
                            'model_weights': weights, 'adaptive_probability': mixture,
                            'fixed_probability': static, 'resolved': y is not None})
        if y is not None:
            outcomes.append(y)
            adaptive.append(mixture)
            baseline.append(static)
            for k in names:
                series[k].append(p[k])
    while index < len(labels):
        update()
    report = {'schema': 'tga-calibration-report/1', 'input_sha256': fingerprint(model),
              'scope': model['scope'], 'asof': now.isoformat(), 'forecast_count': len(records),
              'resolved_count': len(labels), 'unresolved_count': len(records)-len(labels),
              'predictions': predictions, 'posterior_model_weights': _weights(logs),
              'adaptive': _metrics(adaptive, outcomes, model['bins']),
              'fixed_prior': _metrics(baseline, outcomes, model['bins']),
              'models': {k: _metrics(series[k], outcomes, model['bins']) for k in names},
              'provenance_authenticated': False, 'independence_verified': False,
              'empirical_validity_established': False, 'promotion_authorized': False,
              'execution_authorized': False, 'human_review_required': True}
    return {'report': report, 'sha256': fingerprint(report)}


def replay(model, submitted):
    if not strict_equal(submitted, analyze(model)):
        raise ValueError('Calibration report mismatch')
    return True
