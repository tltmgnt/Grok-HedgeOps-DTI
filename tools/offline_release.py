"""Build and verify a fixed synthetic demonstration ZIP, never customer data."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile

import commercial_pilot as pilot
import commercial_review as review
import pilot_scope as scope
import customer_demo as demo
import launch_readiness as launch

README = """REMETHEON | Synthetic offline review preview

Open customer-demo.html locally. The accompanying JSON files record a
fixed synthetic review, hypothetical economics and launch audit. Launch is
HOLD; no customer acceptance, payment, trading, spending or deployment is
authorized. Do not place customer data or credentials in this package.
This is a demonstration artifact, not installable software or a hosted product.
The manifest fingerprints content, not authorship or legal clearance.
Source: https://github.com/tltmgnt/MathOS and
https://github.com/tltmgnt/Grok-HedgeOps-DTI (Apache-2.0 root licenses).
Review applicable rights and notices before external distribution.
"""
NAMES = ('customer-demo.html', 'launch-audit.json', 'pilot-scenario.json',
         'review.json', 'README.txt', 'manifest.json')
MAX_ARCHIVE = 1024 * 1024


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def build(mathos_root):
    # Generate known synthetic content; never walk or copy a user directory.
    entries = {'review.json': json_bytes(review.build(mathos_root)),
               'pilot-scenario.json': json_bytes(scope.build(scope.DEFAULT)),
               'customer-demo.html': (demo.build(mathos_root) + '\n').encode('utf-8')}
    with tempfile.TemporaryDirectory(prefix='remetheon-preview-') as tmp:
        root = Path(tmp)
        for name, data in entries.items():
            (root / name).write_bytes(data)
        audit = launch.audit(root, mathos_root)
    if audit['report']['launch_disposition'] != 'HOLD' or audit['report']['launch_authorized'] is not False:
        raise ValueError('Unexpected launch state')
    entries['launch-audit.json'] = json_bytes(audit)
    entries['README.txt'] = README.encode('utf-8')
    entries['manifest.json'] = json_bytes({
        'schema': 'offline-release/1', 'kind': 'SYNTHETIC_ONLY',
        'launch_disposition': 'HOLD', 'distribution_clearance': False,
        'customer_data_included': False, 'deployment_authorized': False,
        'files': {name: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
                  for name, data in entries.items()},
    })
    result = io.BytesIO()
    with zipfile.ZipFile(result, 'w', compression=zipfile.ZIP_STORED) as z:
        for name in sorted(NAMES):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            z.writestr(info, entries[name])
    data = result.getvalue()
    if len(data) > MAX_ARCHIVE:
        raise ValueError('Generated archive exceeds size limit')
    return data


def verify(path, mathos_root):
    # Never extract or parse an untrusted archive. Compare exact expected bytes.
    with Path(path).open('rb') as stream:
        received = stream.read(MAX_ARCHIVE + 1)
    if len(received) > MAX_ARCHIVE:
        raise ValueError('Archive exceeds size limit')
    return received == build(mathos_root)


def write_new(path, data):
    # Stage in the same trusted directory; publish only a complete file.
    # Hard-link creation is exclusive and does not replace existing targets.
    path = Path(path)
    fd, staging = tempfile.mkstemp(prefix='.remetheon-', dir=path.parent)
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
    parser.add_argument('--mathos', required=True, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--output', type=Path)
    group.add_argument('--verify', type=Path)
    args = parser.parse_args()
    try:
        if args.verify:
            if not verify(args.verify, args.mathos):
                raise ValueError('Archive differs from regenerated synthetic release')
            print('RELEASE_REPLAY_PASS (synthetic only; launch HOLD)')
        else:
            data = build(args.mathos)
            write_new(args.output, data)
            print('SHA256 ' + hashlib.sha256(data).hexdigest())
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        parser.exit(1, 'RELEASE_FAIL: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
