"""Manual pinned-source TGA candidate verification; never release authority."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PINS = dict(line.split() for line in '''
tga_core/__init__.py c6d8bbc1241a41b859ef4359d2e0e7ce81756942
tga_core/bitset.py 6bfd7d5474241fadaea86952ed3f0da117e5be88
tga_core/dynamic.py 259f301c9663c6ddeee77d457d554e16e7d06b0e
tga_core/optimization.py 5838448b8b8dd0d3c76bcbce8bb4c199253fc52c
tga_core/persistence.py 05ca84b3a0092ab61e8a18e9f824e88f2bb3f3a3
tga_core/provenance.py 011b9e0a671ce2e4b76af894a4030de8949f1d4c
tga_core/structural.py fa6a09c60b93e026ad788f2f7f1c8d75bf4db9e0
tests/test_tga_bitset.py dbdade3048dca063507f2c08d438eca3ce6f45db
tests/test_tga_core.py 02ccbabbee65abebc62623811e5e42cd4347f125
tests/test_tga_dynamic.py f54d741a849f1b940203e8c4d920ca9180ba5595
tests/test_tga_hardening.py d8d470fcdf9a010ca35bfb315cbd96d46b9029c4
tests/test_tga_integration.py f6323eb5b2ac5e6b9f2a8beb1b1baf24917f479b
tests/test_tga_optimization.py 93965b52598ede86b94664cd4c12f7608ce63f37
tests/test_tga_persistence.py c9943e8b1134d243e482bcce0789c564e888682b
tests/test_tga_provenance.py c91ef649443ff46c20b560ef1c63e883e6436692
tests/test_tga_review.py 598f2109676bb7c1c00fbc6adba651bdd7088729
tests/test_tga_structural.py 81aadabe6bd42cf13d13b5d0492881815480bf81
tools/tga_compare.py 0b94b48b64e4d41d0c8541c881148ee9976a4c6f
tools/tga_review.py c2fe39d4114082a951718a7ca1040a13b125d3ba
evidence_tect/check.py 75bb4381446630c00b078a025d61c3934a91bf20
'''.strip().splitlines())
NATIVE_PIN = '669686b761d91f6da4ad29f87b29ec280b346627'
ARCHIVE_SHA = 'cec110b038bbc65906628cd1115dc8287fc6514e050fd78b70e87bdfdc2ccfcc'
MAX_FILE = 1024 * 1024
EXPECTED_TESTS = 59


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def checked(path, expected):
    with path.open('rb') as stream:
        data = stream.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError('Source exceeds size limit')
    if hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest() != expected:
        raise ValueError('Source fingerprint mismatch: ' + path.name)
    return data


def stage(source, destination):
    source = Path(source).resolve(strict=True)
    observed = {}
    for name, expected in sorted(PINS.items()):
        path = (source / name).resolve(strict=True)
        if not path.is_relative_to(source) or not path.is_file():
            raise ValueError('Invalid source path: ' + name)
        data = checked(path, expected)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        observed[name] = sha(data)
    return observed


def execute(root, code, stream):
    env = {k: os.environ[k] for k in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'TMPDIR') if k in os.environ}
    result = subprocess.run([sys.executable, '-I', '-B', '-c',
                             'import sys; sys.path.insert(0, ".")\n' + code],
                            cwd=root, env=env, capture_output=True, text=True, timeout=120)
    stream.write(result.stderr)
    if result.returncode:
        raise ValueError('Scoped verification subprocess failed')
    return result.stdout


def audit(source, native_engine=None, stream=sys.stderr):
    """Use only fixed pinned sources from a trusted checkout, not a sandbox."""
    with tempfile.TemporaryDirectory(prefix='tga-candidate-') as tmp:
        root = Path(tmp)
        observed = stage(source, root)
        execute(root, f'''import unittest
suite = unittest.TestLoader().discover('tests', pattern='test_tga*.py')
r = unittest.TextTestRunner(verbosity=1).run(suite)
if r.testsRun != {EXPECTED_TESTS} or not r.wasSuccessful() or r.skipped or r.expectedFailures or r.unexpectedSuccesses:
    raise SystemExit(1)
''', stream)
        execute(root, 'from evidence_tect.check import selftest; selftest()', stream)
        archive = execute(root, 'from tools.tga_review import build, digest; print(digest(build()))', stream).strip()
        if archive != ARCHIVE_SHA:
            raise ValueError('Synthetic archive fingerprint mismatch')
        native = {'status': 'NOT_RUN', 'scope': 'Pinned native source slice only, not full checkout'}
        if native_engine is not None:
            path = Path(native_engine).resolve(strict=True)
            data = checked(path, NATIVE_PIN)
            (root / 'native').mkdir()
            (root / 'native/tga_engine.py').write_bytes(data)
            result = json.loads(execute(root, '''from types import SimpleNamespace
from native import tga_engine
from tools.tga_compare import compare
import json
rows = compare(tga_engine, SimpleNamespace, repetitions=1)['fixtures']
print(json.dumps([{k:v for k,v in r.items() if not k.endswith('_ms')} for r in rows]))
''', stream))
            if len(result) != 12 or any(row.get('agreement') is not True for row in result):
                raise ValueError('Native comparison incomplete')
            native.update(status='PASS', source_sha256=sha(data), fixtures=result)
        report = {'schema': 'tga-candidate-verification/1', 'python': sys.version.split()[0],
                  'source_sha256': observed, 'scoped_tests_passed': EXPECTED_TESTS,
                  'tect_selftest': 'PASS', 'synthetic_archive_sha256': archive, 'native_comparison': native,
                  'full_repository_verified': False, 'native_checkout_verified': False,
                  'independent_validation': False, 'release_disposition': 'HOLD',
                  'execution_authorized': False, 'deployment_authorized': False}
        return {'report': report, 'sha256': sha(canonical(report))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native-engine', type=Path, help='Optional local pinned MathOS tga_engine.py')
    args = p.parse_args()
    try:
        print(json.dumps(audit(Path(__file__).resolve().parents[1], args.native_engine), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        p.exit(1, 'CANDIDATE_VERIFICATION_FAIL: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
