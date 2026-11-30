"""Manual offline TGA review and synthetic release replay; no authority."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile

from tga_core import bitset, dynamic, optimization, persistence, provenance, structural, strict_equal

MAX_INPUT = 512 * 1024
MAX_REPORT = 4 * 1024 * 1024


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key: ' + key)
        result[key] = value
    return result


def read_bytes(path, limit):
    with Path(path).open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('File exceeds size limit')
    return data


def read_json(path, limit):
    def reject_constant(value):
        raise ValueError('Nonfinite JSON constant')
    return json.loads(read_bytes(path, limit).decode('utf-8'), object_pairs_hook=unique,
                      parse_constant=reject_constant)


def run(request, root=None):
    if not isinstance(request, dict) or len(canonical(request)) > MAX_INPUT:
        raise ValueError('Expected bounded request object')
    mode = request.get('mode')
    if mode == 'structural' and set(request) == {'mode', 'model'}:
        result = {'diagnostic': structural.analyze(request['model'])}
    elif mode == 'persistence' and set(request) == {'mode', 'matrix'}:
        result = {'diagnostic': persistence.analyze(request['matrix'])}
    elif mode in ('metadata', 'tect'):
        keys = {'mode', 'model', 'events', 'asof', 'resources'}
        if mode == 'tect':
            keys |= {'register', 'bindings'}
        if set(request) != keys:
            raise ValueError('Unexpected review fields')
        model, events, asof = (request[k] for k in ('model', 'events', 'asof'))
        if mode == 'tect':
            if root is None:
                raise ValueError('Trusted local root required for TECT')
            evidence = provenance.review(model, events, request['register'], request['bindings'], asof, Path(root).resolve(strict=True))
            projected = evidence['report']['projection']['snapshot']['mathos_model']
        else:
            evidence = dynamic.temporal_snapshot(model, events, asof)
            projected = evidence['snapshot']['projection']['snapshot']['mathos_model']
        exact = bitset.analyze(projected)
        resources = request['resources']
        planned = None
        if resources is not None:
            if not isinstance(resources, dict) or set(resources) != {'tasks', 'mandatory', 'budget', 'used', 'reserve'}:
                raise ValueError('Unexpected resource fields')
            planned = optimization.plan(exact['report']['minimal_completion_sets'], **resources)
        result = {'evidence': evidence, 'exact': exact, 'plan': planned}
    else:
        raise ValueError('Unknown mode or fields')
    data = {'schema': 'tga-review/1', 'mode': mode, 'request_sha256': digest(canonical(request)),
            'result': result, 'release_disposition': 'HOLD', 'provenance_authenticated': False,
            'execution_authorized': False, 'spending_authorized': False,
            'promotion_authorized': False, 'human_review_required': True}
    packet = {'report': data, 'sha256': digest(canonical(data))}
    if len(canonical(packet)) > MAX_REPORT:
        raise ValueError('Report exceeds size limit')
    return packet


def replay(request, submitted, root=None):
    if not strict_equal(submitted, run(request, root)):
        raise ValueError('Review report mismatch')
    return True


def examples():
    def v(n):
        return {'cost_microunits': n, 'minutes': n, 'calls': 0}
    return {
        'review': {'mode': 'metadata', 'asof': '2026-01-02T00:00:00Z', 'events': [],
                   'model': {'schema': 'tga-core/1', 'goal': 'T', 'claims': {
                       'A': {'state': 'established_external', 'routes': []},
                       'B': {'state': 'open', 'routes': []},
                       'T': {'state': 'derived', 'routes': [['A'], ['B']]}},
                       'evidence': {'A': {'sha256': 'a'*64, 'source': 'synthetic',
                                          'known_at': '2026-01-01T00:00:00Z',
                                          'expires_at': '2026-01-02T00:00:00Z'}}},
                   'resources': {'tasks': {'A': v(2), 'B': v(3), 'Review': v(1)},
                                 'mandatory': ['Review'], 'budget': v(4), 'used': v(0), 'reserve': v(0)}},
        'structural': {'mode': 'structural', 'model': {'schema': 'tga-structural/1',
                       'domains': {'A': 2, 'B': 2, 'C': 2}, 'constraints': [
                           {'scope': ['A', 'B', 'C'], 'allowed': [[0,0,0],[0,1,1],[1,0,1],[1,1,0]]}]}},
        'persistence': {'mode': 'persistence', 'matrix': [[0,1,2,1],[1,0,1,2],[2,1,0,1],[1,2,1,0]]}}


def build():
    """Fixed synthetic research outputs only; never copy operator files."""
    entries = {}
    for name, request in examples().items():
        packet = run(request)
        replay(request, packet)
        entries[name + '-input.json'] = canonical(request) + b'\n'
        entries[name + '-report.json'] = canonical(packet) + b'\n'
    entries['manifest.json'] = canonical({'schema': 'tga-synthetic-release/1', 'kind': 'SYNTHETIC_ONLY',
        'release_disposition': 'HOLD', 'distribution_clearance': False, 'deployment_authorized': False,
        'files': {k: {'bytes': len(v), 'sha256': digest(v)} for k, v in entries.items()}}) + b'\n'
    target = io.BytesIO()
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archive.writestr(info, data)
    data = target.getvalue()
    if len(data) > MAX_REPORT:
        raise ValueError('Archive exceeds size limit')
    return data


def write_new(path, data):
    path = Path(path)
    fd, staging = tempfile.mkstemp(prefix='.tga-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(staging, path)
    finally:
        os.unlink(staging)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('run', 'replay', 'build', 'verify'))
    parser.add_argument('path', type=Path)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--root', type=Path)
    args = parser.parse_args()
    try:
        if args.operation in ('build', 'verify'):
            if args.report is not None or args.root is not None:
                raise ValueError('Synthetic package accepts no operator inputs')
            expected = build()
            if args.operation == 'build':
                write_new(args.path, expected)
                print('SHA256 ' + digest(expected))
            else:
                if read_bytes(args.path, MAX_REPORT) != expected:
                    raise ValueError('Synthetic archive mismatch')
                print('REPLAY_PASS (synthetic only; release HOLD)')
        else:
            request = read_json(args.path, MAX_INPUT)
            if args.operation == 'run' and args.report is None:
                print(canonical(run(request, args.root)).decode('utf-8'))
            elif args.operation == 'replay' and args.report is not None:
                replay(request, read_json(args.report, MAX_REPORT), args.root)
                print('REPLAY_PASS (advisory only)')
            else:
                raise ValueError('Use --report only for replay')
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        parser.exit(1, 'TGA review failed: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
