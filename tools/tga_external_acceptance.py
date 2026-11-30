"""Optional offline comparisons using external graph, algebra and scoring libraries."""
import argparse
from datetime import datetime, timedelta, timezone
from itertools import combinations
import json
from math import isclose
from random import Random

from tga_core import calibration, persistence, fingerprint

SEED = 3101


def graph_reference(matrix, report):
    import networkx as nx
    from sympy import GF
    from sympy.polys.matrices import DomainMatrix

    n = len(matrix)
    edges = list(combinations(range(n), 2))
    positions = {e:i for i,e in enumerate(edges)}
    g = nx.Graph()
    g.add_nodes_from(range(n))
    g.add_weighted_edges_from((i,j,matrix[i][j]) for i,j in edges)
    weights = sorted(d['weight'] for _,_,d in nx.minimum_spanning_tree(g).edges(data=True))
    expected = [{'birth':0,'death':w} for w in weights if w] + [{'birth':0,'death':None}]
    if report['h0'] != expected or report['zero_length_pairs']['h0'] != weights.count(0):
        raise ValueError('External MST H0 mismatch')

    def vector(es):
        row = [0]*len(edges)
        for i,j in es:
            row[positions[tuple(sorted((i,j)))]] ^= 1
        return row

    def rank(rows):
        return DomainMatrix.from_list(rows, GF(2)).rank() if rows and edges else 0

    levels = sorted({x for row in matrix for x in row})
    cycles, boundaries = {}, {}
    for t in levels:
        sub = nx.Graph()
        sub.add_nodes_from(range(n))
        sub.add_edges_from((i,j) for i,j in edges if matrix[i][j] <= t)
        cycles[t] = [vector(zip(c,c[1:]+c[:1])) for c in nx.cycle_basis(sub)]
        boundaries[t] = [vector(combinations(c,2)) for c in combinations(range(n),3)
                         if all(sub.has_edge(i,j) for i,j in combinations(c,2))]
    pairs = 0
    for j,t in enumerate(levels):
        boundary_rank = rank(boundaries[t])
        for s in levels[:j+1]:
            # Image of cycles at s in the quotient by boundaries at t.
            want = rank(cycles[s]+boundaries[t])-boundary_rank
            got = sum(b['birth'] <= s and (b['death'] is None or t < b['death']) for b in report['h1'])
            if want != got:
                raise ValueError('External GF(2) H1 rank mismatch')
            pairs += 1
    return pairs


def score_reference(model, report):
    from sklearn.metrics import brier_score_loss, log_loss
    records = {r['id']:r for r in model['records']}
    rows = [p for p in report['predictions'] if records[p['id']]['outcome'] is not None]
    y = [records[p['id']]['outcome'] for p in rows]
    comparisons = [('adaptive', [p['adaptive_probability'] for p in rows], report['adaptive']),
                   ('fixed', [p['fixed_probability'] for p in rows], report['fixed_prior'])]
    comparisons += [(k,[records[p['id']]['probabilities_ppm'][k]/1000000 for p in rows], report['models'][k]) for k in sorted(model['priors'])]
    for _,p,observed in comparisons:
        for key,expected in [('brier',brier_score_loss(y,p)), ('log_loss_nats',log_loss(y,p,labels=[0,1]))]:
            if not isclose(observed[key],float(expected),rel_tol=1e-12,abs_tol=1e-12):
                raise ValueError('External forecast scoring mismatch: '+key)
    return 2*len(comparisons)


def forecast(rng):
    start = datetime(2026,1,1,tzinfo=timezone.utc)
    records = []
    for i in range(12):
        t = start+timedelta(days=i)
        records.append({'id':f'R{i}', 'forecast_at':t.isoformat(),
                        'known_at':(t+timedelta(days=rng.randint(1,4))).isoformat() if i<10 else None,
                        'outcome':rng.randrange(2) if i<10 else None,
                        'probabilities_ppm':{k:rng.randint(1,999999) for k in ('A','B','C')}})
    rng.shuffle(records)
    return {'schema':'tga-calibration/1','scope':'Synthetic','asof':(start+timedelta(days=20)).isoformat(),
            'priors':{'A':1,'B':2,'C':3},'bins':5,'records':records}


def audit():
    import networkx
    import sympy
    import sklearn
    rng = Random(SEED)
    pairs = scores = 0
    for i in range(80):
        n = 1+i%8
        matrix = [[0]*n for _ in range(n)]
        for a,b in combinations(range(n),2):
            matrix[a][b] = matrix[b][a] = rng.randrange(5)
        pairs += graph_reference(matrix,persistence.analyze(matrix)['report'])
    for _ in range(60):
        model = forecast(rng)
        scores += score_reference(model,calibration.analyze(model)['report'])
    result = {'schema':'tga-external-comparison/1','seed':SEED,
              'library_versions':{'networkx':networkx.__version__,'sympy':sympy.__version__,'scikit-learn':sklearn.__version__},
              'h0_mst_cases':80,'h1_rank_pairs':pairs,'forecast_models':60,'score_comparisons':scores,
              'status':'PASS','scope':'Synthetic fixtures; external primitives, not full independent persistent homology engine',
              'independent_reviewer_verified':False,'full_repository_verified':False,'empirical_validation':False,
              'release_disposition':'HOLD','execution_authorized':False}
    return {'report':result,'sha256':fingerprint(result)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.parse_args()
    try:
        print(json.dumps(audit(),sort_keys=True,indent=2))
    except (ImportError,ValueError,TypeError,KeyError) as exc:
        p.exit(1,'EXTERNAL_COMPARISON_FAIL: '+str(exc)+'\n')


if __name__ == '__main__':
    main()
