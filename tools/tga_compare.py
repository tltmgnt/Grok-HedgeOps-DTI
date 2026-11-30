"""Offline comparison of bitset oracle and pinned native MathOS antichain solver."""
import argparse
import json
from statistics import median
from time import perf_counter_ns

from tga_core.bitset import analyze


def fixtures():
    for n in (4, 8, 12, 16):
        keys = [f'A{i:02}' for i in range(n)]
        for kind in ('and', 'or', 'paired'):
            claims = {k: {'state': 'open', 'routes': []} for k in keys}
            if kind == 'and':
                routes = [keys]
            elif kind == 'or':
                routes = [[k] for k in keys]
            else:
                for i in range(0, n, 2):
                    claims[f'P{i}'] = {'state': 'derived', 'routes': [[keys[i]], [keys[i+1]]]}
                routes = [[f'P{i}' for i in range(0, n, 2)]]
            claims['T'] = {'state': 'derived', 'routes': routes}
            yield f'{kind}-{n}', {'schema': 1, 'goal': 'T', 'claims': claims}


def compare(engine, claim_factory, repetitions=5):
    if type(repetitions) is not int or not 1 <= repetitions <= 20:
        raise ValueError('Expected 1–20 repetitions')
    rows = []
    for name, model in fixtures():
        graph = {k: claim_factory(label=k, state=v['state'], routes=tuple(tuple(r) for r in v['routes']), note='')
                 for k, v in model['claims'].items()}
        native_ms, bitset_ms = [], []
        for _ in range(repetitions):
            start = perf_counter_ns()
            native, _ = engine.solve(graph, model['goal'])
            blockers = engine.minimal_blockers(native['minimal_completion_sets'])
            native_ms.append((perf_counter_ns()-start)/1e6)
            start = perf_counter_ns()
            finite = analyze(model)['report']
            bitset_ms.append((perf_counter_ns()-start)/1e6)
            if (native['minimal_completion_sets'] != finite['minimal_completion_sets'] or
                    blockers != finite['minimal_blocking_sets']):
                raise ValueError('Exact solver disagreement: ' + name)
        rows.append({'fixture': name, 'assignments': finite['assignments_evaluated'],
                     'completion_sets': len(finite['minimal_completion_sets']),
                     'blocking_sets': len(finite['minimal_blocking_sets']), 'agreement': True,
                     'native_median_ms': round(median(native_ms), 6),
                     'bitset_median_ms': round(median(bitset_ms), 6)})
    return {'schema': 'tga-comparison/1', 'repetitions': repetitions, 'fixtures': rows,
            'scope': 'Synthetic fixtures; native solve plus blockers vs bitset full report; timings not equivalent API overhead',
            'execution_authorized': False, 'independent_validation': False}


def main():
    from tools.tga_workbench import load_mathos
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mathos', required=True)
    parser.add_argument('--repetitions', type=int, default=5)
    args = parser.parse_args()
    claims, _, engine, _ = load_mathos(args.mathos)
    print(json.dumps(compare(engine, claims.Claim, args.repetitions), indent=2))


if __name__ == '__main__':
    main()
