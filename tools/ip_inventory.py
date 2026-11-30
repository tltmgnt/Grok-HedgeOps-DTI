"""Offline Git-tree dependency and asset inventory; not license clearance or an SBOM."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

ASSET_EXT = {'.docx', '.pdf', '.zip', '.ipynb', '.png', '.jpg', '.jpeg', '.svg',
             '.onnx', '.pt', '.pkl', '.sqlite', '.csv', '.safetensors', '.parquet'}
OTHER_MANIFESTS = {'pyproject.toml', 'setup.py', 'setup.cfg', 'pipfile', 'pipfile.lock',
                   'poetry.lock', 'uv.lock', 'package.json', 'package-lock.json',
                   'pnpm-lock.yaml', 'yarn.lock', 'cargo.toml', 'cargo.lock', 'go.mod',
                   'go.sum', 'lakefile.lean', 'lakefile.toml', 'lake-manifest.json',
                   'lean-toolchain', 'gemfile', 'gemfile.lock'}
MAX_BLOB = 1024 * 1024
MAX_TREE = 25000
REQ = re.compile(r'([A-Za-z0-9][A-Za-z0-9_.-]*)(?:\[[A-Za-z0-9_,. -]+\])?\s*((?:(?:===|==|~=|!=|<=|>=|<|>)\s*[A-Za-z0-9.*+!_-]+\s*,?\s*)*)')
HASH = re.compile(r'\s+--hash=sha256:[0-9a-fA-F]{64}(?=\s|$)')


def classify(path):
    name = PurePosixPath(path).name.lower()
    if re.fullmatch(r'(license|licence|notice|copying)(?:[._-].*)?', name):
        return 'license_notice'
    if re.fullmatch(r'requirements[^/]*\.(txt|in)', name):
        return 'requirements'
    if name in OTHER_MANIFESTS or name.startswith('dockerfile'):
        return 'other_manifest'
    if re.match(r'^\.github/workflows(?:-paused)?/[^/]+\.ya?ml$', path):
        return 'workflow_paused' if path.startswith('.github/workflows-paused/') else 'workflow_active'
    if PurePosixPath(path).suffix.lower() in ASSET_EXT:
        return 'asset'
    return None


def requirements(text):
    records, unresolved = [], []
    pending, start = '', 0
    for number, line in enumerate(text.splitlines(), 1):
        line = re.split(r'\s+#', line.strip(), maxsplit=1)[0].strip()
        if not line or line.startswith('#'):
            continue
        if not pending:
            start = number
        pending += ' ' + line.rstrip('\\').strip()
        if line.endswith('\\'):
            continue
        logical, pending = pending.strip(), ''
        if logical.startswith(('-r ', '-c ', '--requirement ', '--constraint ')):
            unresolved.append({'line': start, 'reason': 'include_requires_review'})
            continue
        clean, hashes = HASH.subn('', logical)
        requirement, sep, _ = clean.partition(';')
        m = REQ.fullmatch(requirement.strip())
        if not m:
            unresolved.append({'line': start, 'reason': 'unsupported_or_direct_reference'})
            continue
        name = re.sub(r'[-_.]+', '-', m[1]).lower()
        version = re.sub(r'\s+', '', m[2])
        records.append({'name': name, 'constraint': version, 'conditional': bool(sep),
                        'exact_pin': bool(re.fullmatch(r'==[A-Za-z0-9.+!_-]+', version)),
                        'declared_sha256_count': hashes, 'line': start})
    if pending:
        unresolved.append({'line': start, 'reason': 'unfinished_continuation'})
    return {'declarations': records, 'unresolved': unresolved}


def git(root, *args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0')
    return subprocess.check_output(['git', '--no-replace-objects', '-C', str(root), *args], timeout=30, env=env)


def inventory(root):
    root = Path(root).resolve(strict=True)
    revision = git(root, 'rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
    entries = git(root, 'ls-tree', '-r', '-z', '--full-tree', revision).split(b'\0')
    if len(entries) > MAX_TREE + 1:
        raise ValueError('Tree exceeds inventory limit')
    rows, special = [], []
    for entry in filter(None, entries):
        header, path_bytes = entry.split(b'\t', 1)
        mode, kind, oid = header.decode('ascii').split()
        path = path_bytes.decode('utf-8')
        if mode == '120000' or kind != 'blob':
            special.append({'path': path, 'mode': mode, 'object': oid})
            continue
        category = classify(path)
        if category is None:
            continue
        size = int(git(root, 'cat-file', '-s', oid))
        row = {'path': path, 'category': category, 'git_blob': oid, 'bytes': size,
               'review_state': 'UNVERIFIED'}
        if category == 'requirements':
            if size > MAX_BLOB:
                row['parse_status'] = 'SIZE_LIMIT'
            else:
                try:
                    row.update(requirements(git(root, 'cat-file', 'blob', oid).decode('utf-8')))
                    row['parse_status'] = 'DECLARATIONS_ONLY'
                except UnicodeDecodeError:
                    row['parse_status'] = 'NON_UTF8'
        rows.append(row)
    report = {'schema': 'ip-inventory/1', 'revision': revision,
              'tracked_entries': len(entries) - 1, 'entries': rows, 'special_entries': special,
              'license_clearance': False, 'vulnerability_clearance': False,
              'ownership_verified': False, 'distribution_authorized': False,
              'scope': 'Tracked HEAD paths and selected Python declarations only; no package resolution, asset content, history, workflow dependencies or legal review.'}
    digest = hashlib.sha256(json.dumps(report, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return {'report': report, 'sha256': digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inventory(args.checkout), indent=2, sort_keys=True))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, 'INVENTORY_FAIL: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
