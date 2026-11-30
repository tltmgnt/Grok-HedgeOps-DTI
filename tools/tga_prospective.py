"""Frozen chronological synthetic/empirical benchmark; no automatic acceptance."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
from random import Random
import re

from tga_core import fingerprint, strict_equal, persistence

SCALE = 1000000
MODES = ('metadata', 'conventional', 'augmented')
THRESHOLDS = (250, 500, 750)
REPLICATES = 1000
SEED = 3201
MAX_BYTES = 1024*1024


def keys(value, expected):
    if not isinstance(value, dict) or set(value) != set(expected.split()):
        raise ValueError('Unexpected fields')


def integer(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def stamp(v):
    if not isinstance(v, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', v):
        raise ValueError('Use canonical UTC timestamps')
    return datetime.strptime(v, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def ident(v):
    return isinstance(v, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}', v)


def ratio(a, b):
    return SCALE*a//b if b else 0


def features(row):
    m = row['matrix']
    if not isinstance(m, list) or not 2 <= len(m) <= 8:
        raise ValueError('Expected 2–8 vertices')
    r = persistence.analyze(m)['report']
    n = len(m)
    edges = list(combinations(range(n), 2))
    tri = list(combinations(range(n), 3))
    meta = row['metadata_ppm']
    if not isinstance(meta, list) or len(meta) != 2 or not all(integer(x, 0, SCALE) for x in meta):
        raise ValueError('Expected two bounded metadata features')
    graph = list(meta) + [ratio(n, 8)]
    for t in THRESHOLDS:
        selected = {(i,j) for i,j in edges if m[i][j] <= t}
        deg = [sum(i in e for e in selected) for i in range(n)]
        components = [set([i]) for i in range(n)]
        for i,j in sorted(selected):
            a = next(c for c in components if i in c)
            b = next(c for c in components if j in c)
            if a is not b:
                a.update(b)
                components.remove(b)
        triangles = sum(all(e in selected for e in combinations(c, 2)) for c in tri)
        wedges = sum(d*(d-1)//2 for d in deg)
        graph += [ratio(len(selected), len(edges)), ratio(len(components), n),
                  ratio(triangles, len(tri)), ratio(3*triangles, wedges),
                  ratio(max(deg), n-1), ratio(sum(d*d for d in deg), n*(n-1)**2),
                  ratio(len(selected)-n+len(components), len(edges))]
    durations = [b['death']-b['birth'] for b in r['h1'] if b['death'] is not None]
    augmented = graph + [ratio(len(durations), len(edges)), ratio(max(durations, default=0), 1000),
                         ratio(sum(durations), 1000*len(edges))]
    return dict(zip(MODES, (list(meta), graph, augmented)))


def prepare(data, protocol_sha):
    keys(data, 'protocol train holdout')
    p, train, holdout = (data[k] for k in ('protocol','train','holdout'))
    keys(p, 'schema cutoff freeze_at end embargo_days min_families min_delta_ppm train_sha256 holdout_sha256')
    if p['schema'] != 'tga-prospective/1' or fingerprint(p) != protocol_sha:
        raise ValueError('Protocol lock mismatch')
    cutoff, freeze, end = (stamp(p[k]) for k in ('cutoff','freeze_at','end'))
    if not cutoff < freeze < end or not integer(p['embargo_days'], 1, 365) or not integer(p['min_families'], 10, 64) or not integer(p['min_delta_ppm'], 1, SCALE):
        raise ValueError('Invalid frozen protocol')
    seen, families, vectors = set(), [set(),set()], [[],[]]
    for split, rows in enumerate((train,holdout)):
        if not isinstance(rows,list) or not 1 <= len(rows) <= 128 or fingerprint(rows) != p[('train_sha256','holdout_sha256')[split]]:
            raise ValueError('Dataset manifest mismatch or size limit')
        for row in rows:
            keys(row, 'id family forecast_at features_known_at metadata_ppm matrix' + (' outcome known_at' if split == 0 else ''))
            if not ident(row['id']) or not ident(row['family']) or row['id'] in seen:
                raise ValueError('Invalid or duplicate record identity')
            seen.add(row['id'])
            families[split].add(row['family'])
            when = stamp(row['forecast_at'])
            if stamp(row['features_known_at']) > when:
                raise ValueError('Future feature availability')
            if split == 0:
                if not integer(row['outcome'],0,1) or not when < stamp(row['known_at']) <= cutoff:
                    raise ValueError('Training label unavailable at cutoff')
            elif not cutoff+timedelta(days=p['embargo_days']) <= when <= freeze:
                raise ValueError('Holdout outside embargo/freeze window')
            vectors[split].append(features(row))
    if families[0] & families[1] or len(families[1]) > 64:
        raise ValueError('Declared family overlap or limit')
    pos = [v for v,r in zip(vectors[0],train) if r['outcome']==1]
    neg = [v for v,r in zip(vectors[0],train) if r['outcome']==0]
    if not pos or not neg:
        raise ValueError('Both training classes required')
    weights = {k:[len(neg)*sum(v[k][j] for v in pos)-len(pos)*sum(v[k][j] for v in neg)
                   for j in range(len(pos[0][k]))] for k in MODES}
    scores = [{'id':r['id'],'family':r['family'], 'scores':{k:sum(a*b for a,b in zip(weights[k],v[k])) for k in MODES}}
              for r,v in zip(holdout,vectors[1])]
    report = {'schema':'tga-prospective-freeze/1','protocol_sha256':protocol_sha,
              'weights':weights,'predictions':scores,'thresholds':list(THRESHOLDS),
              'timestamp_authenticated':False,'execution_authorized':False}
    return {'report':report,'sha256':fingerprint(report)}


def average_precision(scores, outcomes, multiplicities):
    bins = {}
    for s,y,w in zip(scores,outcomes,multiplicities,strict=True):
        n,positive = bins.get(s,(0,0))
        bins[s] = (n+w,positive+w*y)
    total = sum(p for _,p in bins.values())
    count = sum(n for n,_ in bins.values())
    if total == 0 or total == count:
        return None
    n = p = 0
    ap = Fraction(0)
    for k in sorted(bins,reverse=True):
        dn,dp = bins[k]
        n,p = n+dn,p+dp
        if dp:
            ap += Fraction(dp*p,total*n)
    return ap


def evaluate(data, protocol_sha, frozen, freeze_sha, labels):
    expected = prepare(data, protocol_sha)
    if freeze_sha != expected['sha256'] or not strict_equal(expected,frozen):
        raise ValueError('Frozen predictions mismatch')
    rows = expected['report']['predictions']
    if not isinstance(labels,dict) or set(labels) != {r['id'] for r in rows}:
        raise ValueError('Require complete holdout adjudications')
    p = data['protocol']
    outcomes = []
    for r in rows:
        label = labels[r['id']]
        keys(label,'outcome known_at')
        if not integer(label['outcome'],0,1) or not stamp(p['freeze_at']) < stamp(label['known_at']) <= stamp(p['end']):
            raise ValueError('Holdout label must follow freeze and precede evaluation end')
        outcomes.append(label['outcome'])
    scores = {k:[r['scores'][k] for r in rows] for k in MODES}
    ap = {k:average_precision(v,outcomes,[1]*len(rows)) for k,v in scores.items()}
    groups = sorted({r['family'] for r in rows})
    draws, invalid = [],0
    if len(groups) >= p['min_families'] and ap['conventional'] is not None:
        rng = Random(SEED)
        for _ in range(REPLICATES):
            count = Counter(rng.choices(groups,k=len(groups)))
            w = [count[r['family']] for r in rows]
            a,b = (average_precision(scores[k],outcomes,w) for k in ('augmented','conventional'))
            if a is None or b is None:
                invalid += 1
            else:
                draws.append(a-b)
    delta = ap['augmented']-ap['conventional'] if ap['conventional'] is not None else None
    lower = sorted(draws)[24] if len(draws)==REPLICATES else None
    status = 'INCONCLUSIVE' if lower is None else ('CRITERION_MET' if lower > Fraction(p['min_delta_ppm'],SCALE) else 'CRITERION_NOT_MET')
    report = {'schema':'tga-prospective-evaluation/1','freeze_sha256':freeze_sha,'labels_sha256':fingerprint(labels),
              'holdout_rows':len(rows),'declared_families':len(groups),'positives':sum(outcomes),
              'average_precision':{k:float(v) if v is not None else None for k,v in ap.items()},
              'primary_delta':float(delta) if delta is not None else None,'lower_percentile_2_5':float(lower) if lower is not None else None,
              'bootstrap_valid_draws':len(draws),'bootstrap_degenerate_draws':invalid,'seed':SEED,'status':status,
              'empirical_validation_established':False,'provenance_authenticated':False,'interval_coverage_validated':False,
              'release_disposition':'HOLD','execution_authorized':False,'human_review_required':True}
    return {'report':report,'sha256':fingerprint(report)}


def read(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError('Input exceeds size limit')
    def unique(pairs):
        result = {}
        for k,v in pairs:
            if k in result:
                raise ValueError('Duplicate key')
            result[k] = v
        return result
    def reject(value):
        raise ValueError('Nonfinite JSON constant')
    return json.loads(raw, object_pairs_hook=unique, parse_constant=reject)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=('prepare','evaluate'))
    parser.add_argument('dataset',type=Path)
    parser.add_argument('--protocol-sha',required=True)
    parser.add_argument('--frozen',type=Path)
    parser.add_argument('--freeze-sha')
    parser.add_argument('--labels',type=Path)
    args = parser.parse_args()
    try:
        data = read(args.dataset)
        if args.operation=='prepare' and all(x is None for x in (args.frozen,args.freeze_sha,args.labels)):
            packet = prepare(data,args.protocol_sha)
        elif args.operation=='evaluate' and all(x is not None for x in (args.frozen,args.freeze_sha,args.labels)):
            packet = evaluate(data,args.protocol_sha,read(args.frozen),args.freeze_sha,read(args.labels))
        else:
            raise ValueError('Invalid phase arguments')
        print(json.dumps(packet,sort_keys=True,indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:
        parser.exit(1,'PROSPECTIVE_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
