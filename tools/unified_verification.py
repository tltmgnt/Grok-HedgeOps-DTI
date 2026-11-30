"""Manual pinned-source verification; baseline and patch candidate are separate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def pins(text):
    return dict(line.split() for line in text.strip().splitlines())


MATHOS = pins('''
commercialization/demo.py 29975817dd572de2dba552cf7c8db0d09369bc49
commercialization/readiness.py 0f7c3c9271c923be14e5dbf074af4ed69685fc3d
mathos/__init__.py 37b1ba7c0c2e6677257366161ed3ea246cb023c8
mathos/proof_analysis/__init__.py da931c71db368742084f00bb0eb7d2b70337b0dd
mathos/proof_analysis/certification_audit.py 92dc9dd29c34241ef3b6234d50dea7a396324246
mathos/proof_analysis/gap_analysis.py b2f313d296b9f9627877763dab6a065e2e039585
mathos/proof_analysis/tga_engine.py 669686b761d91f6da4ad29f87b29ec280b346627
mathos/proof_analysis/tga_level6.py a52b78dc1feed6a0f25d3524848f87a89965e6c4
mathos/tga_theorem.py 3a4fae297d66fd3fd7b7c2a6a6dd9d5e8c162dd1
tests/test_proof_gap_analysis.py 5ff68df827c9e24cd34e21a2aea3ecd7fce15b70
tests/test_proof_tga_level6.py 8b2211fc8da104983e2c1098bed11de3bc1f1262
tests/test_tga_theorem.py 01a12a95dc3d199d799ce1f7a247484990c3eb6a
''')
CANDIDATE = dict(MATHOS, **{
    'mathos/tga_theorem.py': '93139cbf33508e3c69033b8aa09f12eb48f27b72',
    'tests/test_tga_theorem.py': '2e22d801a951d7afcfa6c6f4998a896e88fc0258',
})
HEDGEOPS = pins('''
market_regime_policy.py c1a9ea815b79dbc208dc1e07889d047c968d92b4
tests/test_commercial_pilot.py 6a9e4d392c48d4593ab3bb8b7131a68ecdda600a
tests/test_commercial_review.py 74c8a75cb93536838ab30c367d7eae0c6ecbe98c
tests/test_customer_demo.py 5abf7fd60d791f18920a868e6bcc2740e7cb5bd8
tests/test_enterprise_acceptance.py 48f2f6590c488c15b3e65339a05a2f6214c501ba
tests/test_ip_inventory.py a6e4d4b3d0a4f52c537615ba1b4982bcc8d265aa
tests/test_launch_readiness.py 6e220b25a07b661fd3cb1b18ad5704e319b0a4c7
tests/test_offline_release.py 3aa0448d1197daf464a372f8b95c4e56e5dfbf04
tests/test_operational_recovery.py 674b6e10b393d9bcdaf6757be644293f5e24b534
tests/test_pilot_scope.py fe528544b409a1bd2fa176f87a5264027b07e28f
tests/test_release_consolidation.py 7a6c77f8115390678a894a84bbcee691a9adda43
tests/test_tga_report_types.py a78a1ea52b9e65118120cf00d588a8cc28dc1b82
tests/test_tga_http.py 05ceedc2fe3f8a640fbed05c17fcf008ce3e5c8c
tests/test_tga_source_trust.py 656015c3ca26bdac8156d9d0c2199853298b0e94
tools/commercial_pilot.py b8c3a347b109c4f5465f55d81e3824ef5b0c9d45
tools/commercial_review.py 7f60b3138adcbdf0f2d149302d3994d90bc6ee90
tools/customer_demo.py 533e9bafe3b9aa58b1e71bd002a3698eb2326180
tools/enterprise_acceptance.py 6967246ca02724134be285bf0d261026566ea154
tools/ip_inventory.py 93bdc021e212ac15970f020bb1707f09de2bbda5
tools/launch_readiness.py 3a8978e2247f507a67b0f455e19f2dbf18639de8
tools/offline_release.py 87297d45e78abf34b321b0ecfbee58e297ebf3f6
tools/pilot_scope.py 5445fe0e8423d3097544b07671c9ec414ecf2e36
tools/tga_workbench.py a918bbf437629ce4859ae9f089555a0598fe6735
tools/tga_workbench.html 16929d4812e2de2ca00ca63b68472e560e134a79
''')
ARCHIVE_SHA = '03e97b86e68c2303c80ab671d485872eedc534961b1f99552b6dce16345883b6'
ACCEPTANCE_SHA = '48cd80486b80684ab8da1cd011459928cb5151096d28b07132841920e1323cfc'
MAX_BYTES = 1024 * 1024
TEST_SCRIPT = '''import sys, unittest
suite = unittest.TestLoader().discover('tests', pattern=sys.argv[1])
r = unittest.TextTestRunner(verbosity=2).run(suite)
ok = (r.testsRun == int(sys.argv[2]) and r.wasSuccessful() and not
      (r.skipped or r.expectedFailures or r.unexpectedSuccesses))
raise SystemExit(0 if ok else 1)
'''


def bounded(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('Input exceeds size limit')
    return data


def blob_id(data):
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def stage(source, dest, expected):
    source = source.resolve(strict=True)
    observed = {}
    for name, digest in expected.items():
        path = (source / name).resolve(strict=True)
        if not path.is_relative_to(source) or not path.is_file():
            raise ValueError('Invalid source path: ' + name)
        data = bounded(path)
        if blob_id(data) != digest:
            raise ValueError('Source fingerprint mismatch: ' + name)
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        observed[name] = hashlib.sha256(data).hexdigest()
    return observed


def run(root, args, mathos, stream):
    env = {k: os.environ[k] for k in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'TMPDIR') if k in os.environ}
    env.update(PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1', MATHOS_CHECKOUT=str(mathos))
    result = subprocess.run([sys.executable, '-B', *args], cwd=root, env=env,
                            capture_output=True, text=True, timeout=120)
    stream.write(result.stderr)
    if result.returncode:
        raise ValueError('Verification subprocess failed: ' + args[0])
    return result.stdout


def workbench_suites(candidate):
    suites = {'test_tga_report_types.py': 3, 'test_tga_http.py': 8}
    # Production source pins intentionally reject the locally patched candidate.
    if not candidate:
        suites['test_tga_source_trust.py'] = 6
    return suites


def profile(hedgeops, mathos, archive_data, candidate, stream):
    with tempfile.TemporaryDirectory(prefix='remetheon-verification-') as tmp:
        root = Path(tmp)
        h, m = root / 'hedgeops', root / 'mathos'
        source_hashes = {'hedgeops': stage(hedgeops, h, HEDGEOPS),
                         'mathos': stage(mathos, m, CANDIDATE if candidate else MATHOS)}
        archive = root / 'preview.zip'
        archive.write_bytes(archive_data)
        result = json.loads(run(h, ['tools/enterprise_acceptance.py', '--mathos', str(m),
                                   '--archive', str(archive)], m, stream))
        if result.get('sha256') != ACCEPTANCE_SHA or result['report']['scoped_tests_passed'] != 56:
            raise ValueError('Commercial acceptance evidence drift')
        native = {'test_proof_gap_analysis.py': 8, 'test_proof_tga_level6.py': 6,
                  'test_tga_theorem.py': 19 if candidate else 14}
        for filename, count in native.items():
            run(m, ['-c', TEST_SCRIPT, filename, str(count)], m, stream)
        workbench = workbench_suites(candidate)
        for filename, count in workbench.items():
            run(h, ['-c', TEST_SCRIPT, filename, str(count)], m, stream)
        return {'profile': 'LOCAL_PATCH_CANDIDATE' if candidate else 'UPSTREAM_SOURCE_BASELINE',
                'commercial_passed': 56, 'native_passed': sum(native.values()),
                'workbench_passed': sum(workbench.values()), 'workbench_suites': workbench,
                'source_trust_scope': 'BASELINE_ONLY_NOT_APPLICABLE' if candidate else 'TESTED_LOCAL_GIT_FIXTURE',
                'total_passed': 56 + sum(native.values()) + sum(workbench.values()),
                'skipped': 0, 'commercial_acceptance_sha256': result['sha256'],
                'source_sha256': source_hashes, 'upstream_patch_applied': False,
                'known_entailment_type_defect': 'PATCH_TESTED_LOCALLY' if candidate else 'OPEN'}


def audit(hedgeops, mathos, archive, candidate, stream):
    data = bounded(archive)
    if hashlib.sha256(data).hexdigest() != ARCHIVE_SHA:
        raise ValueError('Expected exact synthetic release')
    results = [profile(hedgeops, mathos, data, False, stream)]
    if candidate is not None:
        results.append(profile(hedgeops, candidate, data, True, stream))
    report = {'schema': 'unified-verification/2', 'profiles': results,
              'release_sha256': ARCHIVE_SHA, 'python': sys.version.split()[0],
              'launch_disposition': 'HOLD', 'commercial_gates_closed': 0,
              'mathematical_certification': False, 'launch_authorized': False,
              'scope': 'Pinned source slices and scoped tests only; not full installation, sandbox, independent review or upstream integration.'}
    return {'report': report, 'sha256': hashlib.sha256(json.dumps(report, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mathos', required=True, type=Path)
    p.add_argument('--archive', required=True, type=Path)
    p.add_argument('--candidate', type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(audit(Path(__file__).resolve().parents[1], args.mathos, args.archive, args.candidate, sys.stderr), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        p.exit(1, 'VERIFICATION_FAIL: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
