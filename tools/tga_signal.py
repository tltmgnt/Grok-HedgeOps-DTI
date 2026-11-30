"""Finite feature-collision and conditional-information diagnostics; no inference."""
from collections import Counter, defaultdict
from itertools import combinations
from math import log2

from tga_core import fingerprint, persistence, strict_equal
from tools import tga_challenge as challenge, tga_prospective as base


def signatures(row):
    f = challenge.features(row)
    m = row['matrix']
    n = len(m)
    edges = list(combinations(range(n), 2))
    tri = list(combinations(range(n), 3))
    four = list(combinations(range(n), 4))
    rich = []
    for t in sorted({0, *(m[i][j] for i,j in edges)}):
        chosen = {e for e in edges if m[e[0]][e[1]] <= t}
        triangles = [c for c in tri if all(e in chosen for e in combinations(c,2))]
        rich.append((t, tuple(sorted(sum(i in e for e in chosen) for i in range(n))),
                     tuple(sorted(sum(i in c for c in triangles) for i in range(n))),
                     sum(all(e in chosen for e in combinations(c,2)) for c in four)))
    conventional = tuple(f['weighted'])
    h1 = tuple(f['h1_only'])
    return conventional, (conventional, tuple(rich)), h1


def entropy(counts):
    n = sum(counts.values())
    return -sum(c/n*log2(c/n) for c in counts.values() if c) if n else 0.0


def partition(keys, outcomes):
    groups = defaultdict(Counter)
    for key,y in zip(keys,outcomes,strict=True):
        groups[key][y] += 1
    return {'groups':len(groups), 'singleton_rows':sum(sum(c.values())==1 for c in groups.values()),
            'conditional_entropy_bits':sum(sum(c.values())*entropy(c) for c in groups.values())/len(keys)}


def analyze(rows):
    if not isinstance(rows,list) or not 2 <= len(rows) <= 128:
        raise ValueError('Expected 2–128 diagnostic rows')
    seen = set()
    values, outcomes = [], []
    for row in rows:
        base.keys(row,'id matrix metadata_ppm outcome')
        if not base.ident(row['id']) or row['id'] in seen or not base.integer(row['outcome'],0,1):
            raise ValueError('Invalid diagnostic identity or outcome')
        seen.add(row['id'])
        values.append(signatures(row))
        outcomes.append(row['outcome'])
    result = {}
    for j,name in enumerate(('weighted','richer')):
        before = partition([v[j] for v in values],outcomes)
        after = partition([(v[j],v[2]) for v in values],outcomes)
        groups = defaultdict(list)
        for row,v in zip(rows,values):
            groups[v[j]].append((row['id'],v[2]))
        collisions = [sorted(k for k,_ in group) for group in groups.values() if len({h for _,h in group})>1]
        result[name] = {'baseline':before,'with_h1':after,'h1_collision_groups':sorted(collisions),
                        'conditional_information_bits':max(0.0,before['conditional_entropy_bits']-after['conditional_entropy_bits'])}
    report = {'schema':'tga-signal/1','input_sha256':fingerprint(rows),'rows':len(rows),
              'outcome_entropy_bits':entropy(Counter(outcomes)),'comparisons':result,
              'scope':'In-sample empirical frequencies over exact feature strata; not predictive generalization',
              'empirical_validation_established':False,'execution_authorized':False,'release_disposition':'HOLD'}
    return {'report':report,'sha256':fingerprint(report)}


def replay(rows,submitted):
    if not strict_equal(submitted,analyze(rows)):
        raise ValueError('Signal report mismatch')
    return True


def matrix(n,edges):
    chosen = {tuple(sorted(e)) for e in edges}
    return [[0 if i==j else 100 if tuple(sorted((i,j))) in chosen else 900 for j in range(n)] for i in range(n)]


def witness():
    pairs = [[(0,2),(0,3),(0,4),(0,5),(1,2),(1,3),(2,3),(3,4),(4,5)],
             [(0,1),(0,2),(0,4),(0,5),(1,2),(1,5),(2,3),(2,5),(3,4)]]
    return [{'id':f'G{i}','matrix':matrix(6,e),'metadata_ppm':[500000]*2,'outcome':i} for i,e in enumerate(pairs)]


def atlas_audit():
    """Optional NetworkX atlas; fixed two-weight filtration, not all weighted graphs."""
    import networkx as nx
    groups = [defaultdict(set),defaultdict(set)]
    count = 0
    for graph in nx.graph_atlas_g():
        n = len(graph)
        if n<2:
            continue
        v = signatures({'matrix':matrix(n,graph.edges()),'metadata_ppm':[500000]*2})
        for j in range(2):
            groups[j][v[j]].add(v[2])
        count += 1
    report = {'schema':'tga-signal-atlas/1','networkx':nx.__version__,'graphs':count,
              'weights':[100,900], 'comparisons':{k:{'distinct_signatures':len(g),
                  'h1_collision_groups':sum(len(v)>1 for v in g.values())}
                  for k,g in zip(('weighted','richer'),groups)},
              'scope':'Unlabeled atlas graphs with 2–7 vertices; three normalized H1 features only',
              'empirical_validation_established':False,'execution_authorized':False,'release_disposition':'HOLD'}
    return {'report':report,'sha256':fingerprint(report)}


if __name__ == '__main__':
    import argparse
    import json
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--atlas',action='store_true')
    a = p.parse_args()
    print(json.dumps(atlas_audit() if a.atlas else analyze(witness()),sort_keys=True,indent=2))
