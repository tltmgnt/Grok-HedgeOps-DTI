"""Bounded H0/H1 flag-complex persistence over F2, offline and advisory."""
from . import strict_equal
from hashlib import sha256
from itertools import combinations
import json

MAX_VERTICES = 16
MAX_LEVELS = 32


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                             allow_nan=False).encode()).hexdigest()


def _validate(matrix):
    if not isinstance(matrix, list) or not 1 <= len(matrix) <= MAX_VERTICES:
        raise ValueError('Expected 1–16 vertices')
    n = len(matrix)
    if any(not isinstance(row, list) or len(row) != n for row in matrix):
        raise ValueError('Expected square matrix')
    if any(type(x) is not int or not 0 <= x <= 1000 for row in matrix for x in row):
        raise ValueError('Distances must be integer ticks in [0,1000]')
    if any(matrix[i][i] != 0 or any(matrix[i][j] != matrix[j][i] for j in range(n)) for i in range(n)):
        raise ValueError('Expected symmetric dissimilarities and zero diagonal')
    levels = sorted({x for row in matrix for x in row})
    if len(levels) > MAX_LEVELS:
        raise ValueError('Filtration-level budget exceeded')
    return n, levels


def _rank(vectors):
    """Rank over F2, independent of persistence pairing and simplex order."""
    basis = {}
    for vector in vectors:
        while vector:
            pivot = vector & -vector
            if pivot not in basis:
                basis[pivot] = vector
                break
            vector ^= basis[pivot]
    return len(basis)


def analyze(matrix):
    """Compute positive-length/essential bars and check every persistent rank.

    All vertices born at zero. A simplex enters at maximum edge weight.
    Only the 2-skeleton is needed for H0 and H1. Metric axioms beyond
    symmetry and zero diagonal are not assumed.
    """
    n, levels = _validate(matrix)
    edges = list(combinations(range(n), 2))
    triangles = list(combinations(range(n), 3))
    def weight(s):
        return max((matrix[i][j] for i, j in combinations(s, 2)), default=0)
    simplices = sorted([(0, (i,)) for i in range(n)] +
                       [(weight(s), s) for s in edges + triangles],
                       key=lambda r: (r[0], len(r[1]), r[1]))
    index = {s: i for i, (_, s) in enumerate(simplices)}
    reduced, born, paired = {}, set(), set()
    bars = {0: [], 1: []}
    zero = {0: 0, 1: 0}
    for j, (death, s) in enumerate(simplices):
        column = 0 if len(s) == 1 else sum(1 << index[f] for f in combinations(s, len(s)-1))
        while column and column.bit_length()-1 in reduced:
            column ^= reduced[column.bit_length()-1]
        if not column:
            born.add(j)
            continue
        i = column.bit_length()-1
        reduced[i] = column
        paired.add(i)
        birth, creator = simplices[i]
        dim = len(creator)-1
        if dim in bars:
            if birth == death:
                zero[dim] += 1
            else:
                bars[dim].append({'birth': birth, 'death': death})
    for i in born - paired:
        birth, s = simplices[i]
        if len(s)-1 in bars:
            bars[len(s)-1].append({'birth': birth, 'death': None})
    for rows in bars.values():
        rows.sort(key=lambda r: (r['birth'], r['death'] is None, r['death'] or 0))

    # Independent persistent rank invariant: rank H1(K_s)->H1(K_t)
    # = dim Z1(K_s) - dim(B1(K_t) intersect C1(K_s)). Boundaries are cycles.
    # The intersection dimension is rank(B_t) minus its rank outside C1(K_s).
    edge_index = {e: i for i, e in enumerate(edges)}
    boundary = [(weight(s), sum(1 << edge_index[e] for e in combinations(s, 2))) for s in triangles]
    masks, cycle_dims, components, columns = {}, {}, {}, {}
    for t in levels:
        selected = [e for e in edges if weight(e) <= t]
        masks[t] = sum(1 << edge_index[e] for e in selected)
        rank_d1 = _rank((1 << i) | (1 << j) for i, j in selected)
        components[t] = n - rank_d1
        cycle_dims[t] = len(selected) - rank_d1
        columns[t] = [b for w, b in boundary if w <= t]
    ranks_checked = 0
    for j, t in enumerate(levels):
        boundary_rank = _rank(columns[t])
        for s in levels[:j+1]:
            expected = (components[t], cycle_dims[s] - boundary_rank +
                        _rank(b & ~masks[s] for b in columns[t]))
            observed = tuple(sum(r['birth'] <= s and (r['death'] is None or t < r['death'])
                                 for r in bars[d]) for d in (0, 1))
            if observed != expected:
                raise ValueError('Persistent rank mismatch')
            ranks_checked += 1
    data = {'schema': 'tga-persistence/1', 'matrix_sha256': _digest(matrix),
            'vertices': n, 'simplices': len(simplices), 'levels': levels,
            'h0': bars[0], 'h1': bars[1], 'zero_length_pairs': {'h0': zero[0], 'h1': zero[1]},
            'rank_oracle': {'status': 'PASS', 'level_pairs_checked': ranks_checked},
            'scope': 'Finite integer-weight flag filtration, F2; no causal or semantic inference',
            'execution_authorized': False, 'scientific_validity_established': False}
    return {'report': data, 'sha256': _digest(data)}


def replay(matrix, submitted):
    if not strict_equal(submitted, analyze(matrix)):
        raise ValueError('Persistence report mismatch')
    return True
