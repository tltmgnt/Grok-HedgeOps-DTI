"""Experimental exact finite Boolean oracle; no execution or proof authority."""
from . import strict_equal
from hashlib import sha256
import json
import re

MAX_OPEN = 16
MAX_NODES = 128
MAX_EDGES = 512
MAX_OUTPUT = 16384


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                             allow_nan=False).encode()).hexdigest()


def _validate(model):
    if not isinstance(model, dict) or set(model) != {'schema', 'goal', 'claims'} or type(model['schema']) is not int or model['schema'] != 1:
        raise ValueError('Expected schema 1 graph')
    claims, goal = model['claims'], model['goal']
    if not isinstance(claims, dict) or not 1 <= len(claims) <= MAX_NODES or not isinstance(goal, str) or goal not in claims:
        raise ValueError('Invalid graph or goal')
    edges = 0
    for key, node in claims.items():
        if not isinstance(key, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}', key):
            raise ValueError('Invalid claim ID')
        if not isinstance(node, dict) or not {'state', 'routes'} <= node.keys() or not node.keys() <= {'state', 'routes', 'label', 'note'}:
            raise ValueError('Invalid claim record')
        state, routes = node['state'], node['routes']
        if state not in ('open', 'derived', 'established_external') or not isinstance(routes, list) or bool(routes) != (state == 'derived'):
            raise ValueError('Invalid state or routes')
        for field, limit in (('label', 300), ('note', 1500)):
            if field in node and (not isinstance(node[field], str) or len(node[field]) > limit):
                raise ValueError('Invalid claim text')
        for route in routes:
            if not isinstance(route, list) or not route or any(not isinstance(d, str) or d not in claims for d in route) or len(set(route)) != len(route):
                raise ValueError('Invalid route dependency')
            edges += len(route)
            if edges > MAX_EDGES:
                raise ValueError('Edge budget exceeded')
    order, active, done = [], set(), set()

    def visit(key):
        if key in active:
            raise ValueError('Dependency cycle')
        if key not in done:
            active.add(key)
            for route in claims[key]['routes']:
                for dep in route:
                    visit(dep)
            active.remove(key)
            done.add(key)
            order.append(key)

    for key in sorted(claims):
        visit(key)
    reachable, pending = set(), [goal]
    while pending:
        key = pending.pop()
        if key not in reachable:
            reachable.add(key)
            pending.extend(d for r in claims[key]['routes'] for d in r)
    leaves = sorted(k for k in reachable if claims[k]['state'] == 'open')
    if len(leaves) > MAX_OPEN:
        raise ValueError('Reachable open-leaf budget exceeded')
    return claims, goal, [k for k in order if k in reachable], leaves


def analyze(model):
    """Evaluate every reachable Boolean assignment using integer bit vectors.

    With monotone routes, a true assignment is inclusion-minimal exactly when
    removing any single selected leaf makes it false. A withholding mask blocks
    all routes exactly when its complement is false. No partial results escape.
    """
    claims, goal, order, leaves = _validate(model)
    count = 1 << len(leaves)
    full = (1 << count) - 1
    values = {}
    for i, key in enumerate(leaves):
        # Repeating blocks of zero and one; construct in logarithmic steps.
        step = 1 << i
        bits = ((1 << step) - 1) << step
        width = step * 2
        while width < count:
            bits |= bits << width
            width *= 2
        values[key] = bits
    for key in order:
        node = claims[key]
        if node['state'] == 'established_external':
            values[key] = full
        elif node['state'] == 'derived':
            result = 0
            for route in node['routes']:
                part = full
                for dep in route:
                    part &= values[dep]
                result |= part
            values[key] = result
    # Byte indexing avoids shifting a large integer for each assignment.
    table = values[goal].to_bytes((count + 7) // 8, 'little')

    def truth(mask):
        return bool(table[mask >> 3] & (1 << (mask & 7)))

    def minimal(predicate):
        out = []
        for mask in range(count):
            if not predicate(mask):
                continue
            remaining = mask
            while remaining:
                bit = remaining & -remaining
                if predicate(mask ^ bit):
                    break
                remaining ^= bit
            else:
                if len(out) == MAX_OUTPUT:
                    raise ValueError('Output budget exceeded')
                out.append([leaf for i, leaf in enumerate(leaves) if mask & (1 << i)])
        return sorted(out, key=lambda r: (len(r), r))

    completion = minimal(truth)
    blocking = minimal(lambda m: not truth((count - 1) ^ m))
    data = {'schema': 'tga-bitset/1', 'model_sha256': _digest(model),
            'goal': goal, 'reachable_open_leaves': leaves,
            'assignments_evaluated': count, 'satisfying_assignments': values[goal].bit_count(),
            'minimal_completion_sets': completion, 'minimal_blocking_sets': blocking,
            'truth_table_sha256': sha256(table).hexdigest(), 'execution_authorized': False,
            'mathematical_theorem_certified': False,
            'scope': 'Exact finite authored monotone Boolean model; route soundness assumed'}
    return {'report': data, 'sha256': _digest(data)}


def replay(model, submitted):
    if not strict_equal(submitted, analyze(model)):
        raise ValueError('Bitset report mismatch')
    return True
