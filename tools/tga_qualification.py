"""Offline qualification of bounded TGA models; release remains HOLD."""
import argparse
from itertools import combinations, product
from math import comb
import json
from pathlib import Path

from tga_core import analyze, replay, bitset, dynamic, optimization, persistence
from tools.tga_review import examples

EDGES = tuple(combinations(range(4), 2))


def matrices():
    for weights in product(range(3), repeat=len(EDGES)):
        m = [[0] * 4 for _ in range(4)]
        for (i, j), w in zip(EDGES, weights):
            m[i][j] = m[j][i] = w
        yield m


def reference(matrix, report):
    """Enumerate cycle sets and triangle-boundary cosets, no matrix reduction."""
    levels = sorted({x for row in matrix for x in row})
    cycles, boundaries, components = {}, {}, {}
    for level in levels:
        edges = {e for e in EDGES if matrix[e[0]][e[1]] <= level}
        remaining = set(range(4))
        count = 0
        while remaining:
            seen = {min(remaining)}
            while True:
                grown = seen | {v for e in edges if seen.intersection(e) for v in e}
                if grown == seen:
                    break
                seen = grown
            remaining -= seen
            count += 1
        components[level] = count
        cycles[level] = [frozenset(s) for k in range(len(edges)+1)
                         for s in combinations(sorted(edges), k)
                         if all(sum(v in e for e in s) % 2 == 0 for v in range(4))]
        span = {frozenset()}
        for vertices in combinations(range(4), 3):
            triangle = frozenset(combinations(vertices, 2))
            if triangle <= edges:
                span |= {b ^ triangle for b in span}
        boundaries[level] = span
    checked = 0
    for j, t in enumerate(levels):
        for s in levels[:j+1]:
            # A cycle maps to its coset modulo boundaries at t. The image
            # is a finite F2 vector space, so its size is a power of two.
            image = {frozenset(z ^ b for b in boundaries[t]) for z in cycles[s]}
            size = len(image)
            if not size or size & (size - 1):
                raise ValueError('Invalid reference image dimension')
            expected = (components[t], size.bit_length()-1)
            observed = tuple(sum(b['birth'] <= s and (b['death'] is None or t < b['death'])
                                 for b in report[key]) for key in ('h0', 'h1'))
            if expected != observed:
                raise ValueError('External-to-engine rank reference disagreement')
            checked += 1
    return checked


def exhaustive():
    count = pairs = 0
    for matrix in matrices():
        report = persistence.analyze(matrix)['report']
        pairs += reference(matrix, report)
        count += 1
    if count != 729:
        raise ValueError('Incomplete filtration enumeration')
    return {'status': 'PASS', 'filtrations': count, 'level_pairs': pairs,
            'scope': 'All labeled four-vertex integer dissimilarities with edge weights 0,1,2'}


def dense_boundary():
    """Eight-of-sixteen threshold, known combinatorial exact answer."""
    leaves = [f'A{i:02}' for i in range(1, 17)]
    claims = {k: {'state': 'open', 'routes': []} for k in leaves}

    def threshold(n, k):
        name = f'K{n}_{k}'
        if name not in claims:
            if k == n:
                routes = [leaves[:n]]
            elif k == 1:
                routes = [[leaf] for leaf in leaves[:n]]
            else:
                routes = [[threshold(n-1, k)], [leaves[n-1], threshold(n-1, k-1)]]
            claims[name] = {'state': 'derived', 'routes': routes}
        return name

    goal = threshold(16, 8)
    result = bitset.analyze({'schema': 1, 'goal': goal, 'claims': claims})['report']
    for key, k in (('minimal_completion_sets', 8), ('minimal_blocking_sets', 9)):
        expected = [list(x) for x in combinations(leaves, k)]
        if result[key] != expected:
            raise ValueError('Dense boundary disagreement: ' + key)
    return {'status': 'PASS', 'assignments': result['assignments_evaluated'],
            'completion_sets': comb(16, 8), 'blocking_sets': comb(16, 9)}


def native_acceptance(root):
    """Require the real workbench loader, not a mock or standalone engine."""
    from tools.tga_workbench import load_mathos
    engine = load_mathos(root)
    request = examples()['review']
    model, asof = request['model'], request['asof']
    native = analyze(model, asof, engine)
    if replay(model, asof, native, engine) is not True:
        raise ValueError('Native replay failed')
    projected = native['report']['input']['snapshot']['mathos_model']
    exact = bitset.analyze(projected)['report']
    packet = native['report']['native']['packet']
    for key in ('minimal_completion_sets', 'minimal_blocking_sets'):
        if packet[key] != exact[key]:
            raise ValueError('Native/bitset mismatch: ' + key)
    temporal = dynamic.analyze_at(model, request['events'], asof, engine)
    if temporal['report']['native']['packet'] != packet:
        raise ValueError('Temporal/native mismatch')
    planned = optimization.plan_native(model, asof, engine, **request['resources'])
    direct = optimization.plan(exact['minimal_completion_sets'], **request['resources'])
    if planned['report']['plan'] != direct:
        raise ValueError('Native planning mismatch')
    return {'status': 'PASS', 'scope': 'Pinned native checkout, synthetic adapter fixture only'}


def qualify(mathos=None):
    return {'schema': 'tga-qualification/1', 'finite_homology_reference': exhaustive(),
            'dense_exact_boundary': dense_boundary(),
            'native_checkout_adapter': native_acceptance(mathos) if mathos is not None else {'status': 'NOT_RUN'},
            'external_library_comparison': 'NOT_RUN', 'independent_reviewer': 'NOT_VERIFIED',
            'full_repository_suite': 'NOT_VERIFIED', 'market_validation': 'NOT_VERIFIED',
            'release_disposition': 'HOLD', 'execution_authorized': False,
            'deployment_authorized': False, 'human_review_required': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mathos', type=Path, help='Trusted clean pinned MathOS checkout')
    args = parser.parse_args()
    try:
        print(json.dumps(qualify(args.mathos), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        parser.exit(1, 'QUALIFICATION_FAIL: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
