"""Bounded finite relational recovery benchmark, not a homology computation."""
from . import strict_equal
from hashlib import sha256
from itertools import combinations, product
import json
from math import prod
import re


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                             allow_nan=False).encode()).hexdigest()


def analyze(model):
    """Compare exact projection recovery with a constraints-only arity baseline.

    Exact projections use the globally feasible set: an oracle benchmark, not
    a method for recovering unknown constraints without solving the problem.
    """
    if not isinstance(model, dict) or set(model) != {'schema', 'domains', 'constraints'} or model['schema'] != 'tga-structural/1':
        raise ValueError('Invalid structural model')
    domains, constraints = model['domains'], model['constraints']
    if not isinstance(domains, dict) or not 1 <= len(domains) <= 7:
        raise ValueError('Expected 1–7 variables')
    for key, size in domains.items():
        if not isinstance(key, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,31}', key) or type(size) is not int or not 1 <= size <= 16:
            raise ValueError('Invalid variable or domain size')
    names = sorted(domains)
    if prod(domains.values()) > 1024:
        raise ValueError('Assignment budget exceeded')
    if not isinstance(constraints, list) or len(constraints) > 32:
        raise ValueError('Expected at most 32 constraints')
    relations = []
    for constraint in constraints:
        if not isinstance(constraint, dict) or set(constraint) != {'scope', 'allowed'}:
            raise ValueError('Invalid constraint')
        scope, allowed = constraint['scope'], constraint['allowed']
        if not isinstance(scope, list) or not scope or any(not isinstance(v, str) or v not in domains for v in scope) or len(set(scope)) != len(scope):
            raise ValueError('Invalid constraint scope')
        if not isinstance(allowed, list) or len(allowed) > 1024:
            raise ValueError('Invalid relation size')
        rows = set()
        for row in allowed:
            if not isinstance(row, list) or len(row) != len(scope) or any(type(x) is not int or not 0 <= x < domains[v] for v, x in zip(scope, row)):
                raise ValueError('Invalid relation tuple')
            if tuple(row) in rows:
                raise ValueError('Duplicate relation tuple')
            rows.add(tuple(row))
        relations.append((tuple(names.index(v) for v in scope), rows))

    universe = list(product(*(range(domains[v]) for v in names)))

    def project(row, scope):
        return tuple(row[i] for i in scope)

    def local(row, k):
        return all(project(row, scope) in allowed for scope, allowed in relations if len(scope) <= k)

    feasible = {row for row in universe if local(row, len(names))}
    recovered = set(universe)
    results, witnesses = [], []
    for k in range(1, len(names) + 1):
        for scope in combinations(range(len(names)), k):
            permitted = {project(row, scope) for row in feasible}
            excluded = {row for row in recovered if project(row, scope) not in permitted}
            for row in sorted(excluded):
                witnesses.append({'assignment': list(row), 'first_exclusion_order': k,
                                  'scope': [names[i] for i in scope]})
            recovered -= excluded
        baseline = {row for row in universe if local(row, k)}
        if not feasible <= recovered <= baseline:
            raise AssertionError('Recovery containment violated')
        results.append({'order': k, 'projection_recovered': len(recovered),
                        'projection_gap': len(recovered - feasible),
                        'local_recovered': len(baseline), 'local_gap': len(baseline - feasible)})
    if recovered != feasible:
        raise AssertionError('Full-order recovery failed')
    data = {'schema': 'tga-structural-report/1', 'model_sha256': _digest(model),
            'variables': names, 'universe_count': len(universe), 'feasible_count': len(feasible),
            'minimum_exact_order': next(r['order'] for r in results if r['projection_gap'] == 0),
            'minimum_local_order': next(r['order'] for r in results if r['local_gap'] == 0),
            'orders': results, 'exclusion_witnesses': sorted(witnesses, key=lambda w: w['assignment']),
            'scope': 'Finite authored relations; global feasibility oracle used for exact projections',
            'execution_authorized': False, 'mathematical_theorem_certified': False}
    return {'report': data, 'sha256': _digest(data)}


def replay(model, report):
    if not strict_equal(report, analyze(model)):
        raise ValueError('Structural report mismatch')
    return True
