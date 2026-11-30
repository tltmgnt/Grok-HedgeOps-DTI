"""Fixed synthetic graph baseline and barcode perturbation benchmark; advisory only."""
import json
from itertools import combinations
from random import Random

from tga_core.persistence import analyze

EDGES = tuple(combinations(range(6), 2))
FAMILIES = {
    'bipartite': frozenset((i, j) for i in range(3) for j in range(3, 6)),
    'prism': frozenset([(0, 1), (0, 2), (1, 2), (3, 4), (3, 5), (4, 5),
                        (0, 3), (1, 4), (2, 5)]),
}
EPSILON = 2
THRESHOLD = 20
LONG_BAR = 10
SEEDS = (2101, 2102)
CASES_PER_FAMILY = 30


def matrix(family):
    result = [[0]*6 for _ in range(6)]
    for i, j in EDGES:
        result[i][j] = result[j][i] = 10 if (i, j) in FAMILIES[family] else 30
    return result


def graph_features(m):
    edges = {(i, j) for i, j in EDGES if m[i][j] <= THRESHOLD}
    remaining = set(range(6))
    components = 0
    while remaining:
        seen = {min(remaining)}
        while True:
            grown = seen | {v for e in edges if seen.intersection(e) for v in e}
            if grown == seen:
                break
            seen = grown
        remaining -= seen
        components += 1
    return {'edges': len(edges), 'components': components,
            'degree_sequence': sorted(sum(i in e for e in edges) for i in range(6)),
            'cycle_rank': len(edges)-6+components,
            'triangles': sum(set(combinations(t, 2)) <= edges for t in combinations(range(6), 3))}


def long_bars(report):
    return sum(b['death'] is None or b['death']-b['birth'] > LONG_BAR for b in report['h1'])


def within_bottleneck(left, right, epsilon):
    """Exact matching feasibility at epsilon, with diagonal and essential bars.

    Intended for the small generated fixtures, not arbitrary uploaded barcodes.
    """
    essential_l = sorted(b['birth'] for b in left if b['death'] is None)
    essential_r = sorted(b['birth'] for b in right if b['death'] is None)
    if len(essential_l) != len(essential_r) or any(abs(a-b) > epsilon for a, b in zip(essential_l, essential_r)):
        return False
    a = [b for b in left if b['death'] is not None]
    b = [c for c in right if c['death'] is not None]
    n, m = len(a), len(b)
    adjacency = []
    for x in a:
        matches = [j for j, y in enumerate(b) if max(abs(x['birth']-y['birth']), abs(x['death']-y['death'])) <= epsilon]
        if x['death']-x['birth'] <= 2*epsilon:
            matches += list(range(m, m+n))
        adjacency.append(matches)
    for _ in b:
        adjacency.append([j for j, y in enumerate(b) if y['death']-y['birth'] <= 2*epsilon] + list(range(m, m+n)))
    assigned = {}
    def augment(i, seen):
        for j in adjacency[i]:
            if j not in seen:
                seen.add(j)
                if j not in assigned or augment(assigned[j], seen):
                    assigned[j] = i
                    return True
        return False
    return all(augment(i, set()) for i in range(n+m))


def benchmark():
    results = {}
    for family in FAMILIES:
        base = matrix(family)
        report = analyze(base)['report']
        results[family] = {'graph': graph_features(base), 'long_h1': long_bars(report)}
    # Basic baseline is intentionally weak; triangle count is a stronger control.
    weak = lambda g: {k:v for k,v in g.items() if k != 'triangles'}
    if weak(results['bipartite']['graph']) != weak(results['prism']['graph']):
        raise ValueError('Fixture graph controls do not match')
    if [results[f]['long_h1'] for f in FAMILIES] != [4, 2]:
        raise ValueError('Unexpected fixture homology')
    trials = []
    for seed in SEEDS:
        rng = Random(seed)
        for family in FAMILIES:
            base = matrix(family)
            original = analyze(base)['report']
            for _ in range(CASES_PER_FAMILY):
                perturbed = [row[:] for row in base]
                for i, j in EDGES:
                    perturbed[i][j] = perturbed[j][i] = base[i][j]+rng.randint(-EPSILON, EPSILON)
                report = analyze(perturbed)['report']
                if graph_features(perturbed) != results[family]['graph'] or long_bars(report) != results[family]['long_h1']:
                    raise ValueError('Fixture feature instability')
                if not all(within_bottleneck(original[d], report[d], EPSILON) for d in ('h0', 'h1')):
                    raise ValueError('Barcode perturbation bound failed')
                trials.append({'seed': seed, 'family': family})
    return {'schema': 'tga-benchmark/1', 'fixtures': results, 'perturbations_checked': len(trials),
            'dimension_checks': 2*len(trials), 'epsilon': EPSILON, 'seeds': list(SEEDS),
            'weak_graph_signature_distinguishes': False, 'triangle_count_distinguishes': True,
            'long_h1_distinguishes': True, 'incremental_value_over_triangle_count_established': False,
            'scope': 'Synthetic controlled fixtures only; no fitted model or real-world holdout',
            'empirical_market_validation': False, 'independent_validation': False,
            'release_disposition': 'HOLD', 'execution_authorized': False}


if __name__ == '__main__':
    print(json.dumps(benchmark(), indent=2, sort_keys=True))
