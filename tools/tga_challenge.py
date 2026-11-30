"""Stronger frozen graph baselines and topology ablations; offline diagnostics."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
from random import Random

from tga_core import fingerprint, strict_equal
from tools import tga_prospective as base

MODES = ('fixed', 'fixed_h1', 'weighted', 'weighted_h1', 'h1_only')
SEED = 3301


def features(row):
    old = base.features(row)
    m = row['matrix']
    n = len(m)
    edges = list(combinations(range(n), 2))
    triples = list(combinations(range(n), 3))
    # Full edge-weight order statistics, padded to the declared vertex bound.
    weights = sorted(m[i][j] for i,j in edges)
    weighted = old['conventional'] + [1000*x for x in weights] + [0]*(28-len(weights))
    # Integrate ordinary graph statistics over EVERY edge-weight interval,
    # with no label-selected thresholds or persistence calculation here.
    levels = sorted({0, 1000, *weights})
    areas = [0]*4
    for t,u in zip(levels, levels[1:]):
        selected = {(i,j) for i,j in edges if m[i][j] <= t}
        components = [{i} for i in range(n)]
        for i,j in sorted(selected):
            a = next(c for c in components if i in c)
            b = next(c for c in components if j in c)
            if a is not b:
                a.update(b)
                components.remove(b)
        triangles = sum(all(e in selected for e in combinations(c,2)) for c in triples)
        degrees = [sum(i in e for e in selected) for i in range(n)]
        wedges = sum(d*(d-1)//2 for d in degrees)
        stats = [base.ratio(len(components),n), base.ratio(triangles,len(triples)),
                 base.ratio(3*triangles,wedges), base.ratio(len(selected)-n+len(components),len(edges))]
        for j,v in enumerate(stats):
            areas[j] += (u-t)*v
    weighted += [v//1000 for v in areas]
    h1 = old['augmented'][-3:]
    return dict(zip(MODES, (old['conventional'],old['augmented'],weighted,weighted+h1,h1)))


def fit(vectors, outcomes):
    pos = [v for v,y in zip(vectors,outcomes) if y]
    neg = [v for v,y in zip(vectors,outcomes) if not y]
    return [len(neg)*sum(v[j] for v in pos)-len(pos)*sum(v[j] for v in neg)
            for j in range(len(vectors[0]))]


def stump(vectors, outcomes):
    """Fixed single-feature threshold learner, training balanced error only."""
    p, q = sum(outcomes), len(outcomes)-sum(outcomes)
    best = None
    for j in range(len(vectors[0])):
        for t in sorted({-1, *(v[j] for v in vectors)}):
            for direction in (0,1):
                pred = [int((v[j]>t)==bool(direction)) for v in vectors]
                loss = sum((q if y else p) for a,y in zip(pred,outcomes) if a!=y)
                candidate = (loss,j,t,direction)
                if best is None or candidate < best:
                    best = candidate
    return list(best[1:])


def prepare(data, protocol_sha):
    original = base.prepare(data,protocol_sha)
    train = [features(r) for r in data['train']]
    hold = [features(r) for r in data['holdout']]
    y = [r['outcome'] for r in data['train']]
    weights = {k:fit([v[k] for v in train],y) for k in MODES}
    stumps = {k:stump([v[k] for v in train],y) for k in ('weighted','weighted_h1')}
    predictions = []
    for r,v in zip(data['holdout'],hold):
        scores = {k:sum(a*b for a,b in zip(weights[k],v[k])) for k in MODES}
        for k,(j,t,direction) in stumps.items():
            scores[k+'_stump'] = int((v[k][j]>t)==bool(direction))
        predictions.append({'id':r['id'],'family':r['family'],'scores':scores})
    report = {'schema':'tga-challenge-freeze/1','original_freeze_sha256':original['sha256'],
              'protocol_sha256':protocol_sha,'weights':weights,'stumps':stumps,'predictions':predictions,
              'timestamp_authenticated':False,'execution_authorized':False}
    return {'report':report,'sha256':fingerprint(report)}


def evaluate(data, protocol_sha, frozen, freeze_sha, labels):
    expected = prepare(data,protocol_sha)
    if freeze_sha != expected['sha256'] or not strict_equal(frozen,expected):
        raise ValueError('Challenge freeze mismatch')
    original = base.prepare(data,protocol_sha)
    # Reuse complete temporal label validation; retain the old result for comparison.
    previous = base.evaluate(data,protocol_sha,original,original['sha256'],labels)['report']
    rows = expected['report']['predictions']
    y = [labels[r['id']]['outcome'] for r in rows]
    scores = {k:[r['scores'][k] for r in rows] for k in rows[0]['scores']}
    ap = {k:base.average_precision(v,y,[1]*len(y)) for k,v in scores.items()}
    groups = sorted({r['family'] for r in rows})
    draws = []
    invalid = 0
    if len(groups)>=data['protocol']['min_families'] and ap['weighted'] is not None:
        rng = Random(SEED)
        for _ in range(base.REPLICATES):
            counts = Counter(rng.choices(groups,k=len(groups)))
            w = [counts[r['family']] for r in rows]
            a,b = (base.average_precision(scores[k],y,w) for k in ('weighted_h1','weighted'))
            if a is None or b is None:
                invalid += 1
            else:
                draws.append(a-b)
    lower = sorted(draws)[24] if len(draws)==base.REPLICATES else None
    delta = ap['weighted_h1']-ap['weighted'] if ap['weighted'] is not None else None
    status = 'INCONCLUSIVE' if lower is None else ('CRITERION_MET' if lower>Fraction(data['protocol']['min_delta_ppm'],base.SCALE) else 'CRITERION_NOT_MET')
    report = {'schema':'tga-challenge-evaluation/1','freeze_sha256':freeze_sha,'labels_sha256':fingerprint(labels),
              'average_precision':{k:float(v) if v is not None else None for k,v in ap.items()},
              'original_primary_delta':previous['primary_delta'],'strong_primary_delta':float(delta) if delta is not None else None,
              'lower_percentile_2_5':float(lower) if lower is not None else None,'status':status,
              'bootstrap_valid_draws':len(draws),'bootstrap_degenerate_draws':invalid,'seed':SEED,
              'empirical_validation_established':False,'interval_coverage_validated':False,
              'release_disposition':'HOLD','execution_authorized':False,'human_review_required':True}
    return {'report':report,'sha256':fingerprint(report)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation',choices=('prepare','evaluate'))
    p.add_argument('dataset',type=Path)
    p.add_argument('--protocol-sha',required=True)
    p.add_argument('--frozen',type=Path)
    p.add_argument('--freeze-sha')
    p.add_argument('--labels',type=Path)
    a = p.parse_args()
    try:
        data = base.read(a.dataset)
        rest = (a.frozen,a.freeze_sha,a.labels)
        if a.operation=='prepare' and all(x is None for x in rest):
            result = prepare(data,a.protocol_sha)
        elif a.operation=='evaluate' and all(x is not None for x in rest):
            result = evaluate(data,a.protocol_sha,base.read(a.frozen),a.freeze_sha,base.read(a.labels))
        else:
            raise ValueError('Invalid phase arguments')
        print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:
        p.exit(1,'CHALLENGE_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
