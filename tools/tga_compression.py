"""Bounded multilevel representation and extraction-cost benchmark; advisory."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from random import Random
from statistics import median
from time import perf_counter_ns
import tracemalloc

from tga_core import fingerprint, persistence

SEED = 3501


def conventional(matrix):
    """Standalone level-wise descriptor, without persistence or rank reduction."""
    n, levels = persistence._validate(matrix)
    edges = list(combinations(range(n), 2))
    triples = list(combinations(range(n), 3))
    fours = list(combinations(range(n), 4))
    rows = []
    for t in levels:
        chosen = {e for e in edges if matrix[e[0]][e[1]] <= t}
        triangles = [c for c in triples if all(e in chosen for e in combinations(c, 2))]
        components = [{i} for i in range(n)]
        for i,j in sorted(chosen):
            a = next(c for c in components if i in c)
            b = next(c for c in components if j in c)
            if a is not b:
                a.update(b)
                components.remove(b)
        rows.append([t, len(components), sorted(sum(i in e for e in chosen) for i in range(n)),
                     sorted(sum(i in c for c in triangles) for i in range(n)),
                     sum(all(e in chosen for e in combinations(c, 2)) for c in fours)])
    return [n, sorted(matrix[i][j] for i,j in edges), rows]


def topology(matrix):
    bars = [[b['birth'], b['death']] for b in persistence.analyze(matrix)['report']['h1']]
    durations = [b-a for a,b in bars if b is not None]
    return {'barcode': bars, 'summary': [len(durations), max(durations, default=0), sum(durations)],
            'multiplicities': [[a,b,count] for (a,b),count in Counter(map(tuple,bars)).items()]}


def expand(encoded):
    if not isinstance(encoded,list) or len(encoded)>120:
        raise ValueError('Invalid multiplicities')
    bars, seen = [], set()
    for row in encoded:
        if not isinstance(row,list) or len(row)!=3:
            raise ValueError('Invalid multiplicity row')
        a,b,count = row
        if type(a) is not int or not 0<=a<=1000 or (b is not None and (type(b) is not int or not a<b<=1000)) or type(count) is not int or not 1<=count<=120 or (a,b) in seen:
            raise ValueError('Invalid interval or multiplicity')
        seen.add((a,b))
        if len(bars)+count>120:
            raise ValueError('Expanded barcode exceeds bound')
        bars.extend([[a,b] for _ in range(count)])
    return sorted(bars,key=lambda v:(v[0],v[1] is None,v[1] or 0))


def witness(offset=0):
    """Two disjoint square cycles; preserve durations while shifting endpoints."""
    m = [[0 if i==j else 900 for j in range(8)] for i in range(8)]
    for start,birth,death in ((0,100+offset,300+offset),(4,200+offset,600+offset)):
        for i,j in combinations(range(start,start+4),2):
            m[i][j] = m[j][i] = birth if (j-i)%2 else death
    return m


def corpus():
    rng = Random(SEED)
    rows = [witness(),witness(50)]
    for i in range(60):
        n = 4+i%5
        m = [[0]*n for _ in range(n)]
        for a,b in combinations(range(n),2):
            m[a][b] = m[b][a] = rng.choice([0,100,300,500,900])
        rows.append(m)
    return rows


def size(v):
    return len(json.dumps(v,separators=(',',':'),allow_nan=False).encode())


def audit():
    matrices = corpus()
    g = [conventional(m) for m in matrices]
    h = [topology(m) for m in matrices]
    if any(expand(v['multiplicities']) != v['barcode'] for v in h):
        raise ValueError('Barcode reconstruction mismatch')
    groups = defaultdict(set)
    for v in h:
        groups[tuple(v['summary'])].add(tuple(map(tuple,v['barcode'])))
    report = {'schema':'tga-compression/1','seed':SEED,'matrix_count':len(matrices),
              'corpus_sha256':fingerprint(matrices),
              'serialized_bytes':{'conventional':sum(map(size,g)), **{k:sum(size(v[k]) for v in h) for k in h[0]}},
              'distinct_barcodes':len({tuple(map(tuple,v['barcode'])) for v in h}),
              'distinct_summaries':len(groups),
              'summary_collision_groups':sum(len(v)>1 for v in groups.values()),
              'exact_reconstructions':len(h),'witness':[h[0],h[1]],
              'empirical_validation_established':False,'execution_authorized':False,'release_disposition':'HOLD'}
    return {'report':report,'sha256':fingerprint(report)}


def profile():
    matrices = corpus()
    result = {}
    for name,fn in [('conventional',conventional),('rank_checked_topology',topology)]:
        times = []
        for _ in range(5):
            start = perf_counter_ns()
            batch = [fn(m) for m in matrices]
            times.append(perf_counter_ns()-start)
            del batch
        tracemalloc.start()
        try:
            batch = [fn(m) for m in matrices]
            _,peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        result[name] = {'median_batch_ns':median(times),'peak_traced_python_bytes':peak}
        del batch
    return result


if __name__=='__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile',action='store_true')
    a = p.parse_args()
    packet = audit()
    if a.profile:
        packet['local_profile'] = profile()
    print(json.dumps(packet,sort_keys=True,indent=2,allow_nan=False))
