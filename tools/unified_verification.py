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
tools/_reviewed/commercialization/demo.py 29975817dd572de2dba552cf7c8db0d09369bc49
tools/_reviewed/commercialization/readiness.py 0f7c3c9271c923be14e5dbf074af4ed69685fc3d
tools/_reviewed/mathos/__init__.py 37b1ba7c0c2e6677257366161ed3ea246cb023c8
tools/_reviewed/mathos/proof_analysis/__init__.py da931c71db368742084f00bb0eb7d2b70337b0dd
tools/_reviewed/mathos/proof_analysis/certification_audit.py 92dc9dd29c34241ef3b6234d50dea7a396324246
tools/_reviewed/mathos/proof_analysis/gap_analysis.py b2f313d296b9f9627877763dab6a065e2e039585
tools/_reviewed/mathos/proof_analysis/tga_engine.py 669686b761d91f6da4ad29f87b29ec280b346627
tools/_reviewed/mathos/proof_analysis/tga_level6.py a52b78dc1feed6a0f25d3524848f87a89965e6c4
tools/_reviewed/mathos/tga_theorem.py 3a4fae297d66fd3fd7b7c2a6a6dd9d5e8c162dd1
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
tools/commercial_pilot.py 967c9c44e6f483741144858eb1e794b2e01d38c9
tools/commercial_review.py 7f60b3138adcbdf0f2d149302d3994d90bc6ee90
tools/customer_demo.py 533e9bafe3b9aa58b1e71bd002a3698eb2326180
tools/enterprise_acceptance.py 6967246ca02724134be285bf0d261026566ea154
tools/ip_inventory.py 93bdc021e212ac15970f020bb1707f09de2bbda5
tools/launch_readiness.py 3a8978e2247f507a67b0f455e19f2dbf18639de8
tools/offline_release.py 87297d45e78abf34b321b0ecfbee58e297ebf3f6
tools/pilot_scope.py 5445fe0e8423d3097544b07671c9ec414ecf2e36
tools/tga_workbench.py 6a431c88ad910f2bd35f1cd0df69ef6de7c205d8
tools/tga_workbench.html 16929d4812e2de2ca00ca63b68472e560e134a79
''')
# Exact SHA-256 digests independently derived in TRU-24 CI job 142246498921.
# SHA-1 is retained solely for historical Git object identity, not trust.
SHA256_PINS = pins('''
01a12a95dc3d199d799ce1f7a247484990c3eb6a 1a18e83537cbc64615483d0a76220b6240967b92504e0e1a46f8cfbe3fbe48bf
05ceedc2fe3f8a640fbed05c17fcf008ce3e5c8c 0d00202376bdf7c6c78b14b2e1abcf08341cfe63c5ed63de99831c50924a28b8
0f7c3c9271c923be14e5dbf074af4ed69685fc3d cac2ec2f3c7c612cd671be157adc8cccdfa6d5dab728b8f4f43f6df068c96f5d
16929d4812e2de2ca00ca63b68472e560e134a79 a86d34e8b990264d4129c592c190a42f23ee45c3445572f8977fa3363b2bc575
29975817dd572de2dba552cf7c8db0d09369bc49 b822ac21138ffa05de8d440bb677600dfe88f36a55af509d8cdd967614a7477b
2e22d801a951d7afcfa6c6f4998a896e88fc0258 59e8ac55c8c62af29b70715acdeb24698e1f0f98ba050f4756115b6f70f75350
37b1ba7c0c2e6677257366161ed3ea246cb023c8 e92f29f1379b38e638e43bde7d3969896157184d77d571a8546ae3ca125521c9
3a4fae297d66fd3fd7b7c2a6a6dd9d5e8c162dd1 a51ac7448521b6041bbea131bf547ac88f8d529aa08280198c702b67834290f5
3a8978e2247f507a67b0f455e19f2dbf18639de8 b555855d67baec1eb26d94ed9549a1a09eb1d3f7e80267f619bfa7d60dc323c7
3aa0448d1197daf464a372f8b95c4e56e5dfbf04 b913f2e4d60d13075c3684627dbf3bd678630eead53509e1af6cd6a2a58f963f
48f2f6590c488c15b3e65339a05a2f6214c501ba c664d51f37b09b679de98d61df4dc74355b41bfbabc6b6ecd5acb2c888a964bd
533e9bafe3b9aa58b1e71bd002a3698eb2326180 817571ee9bb8ee9539a9694cdb6f71f916e78ac40cfd354d0ad6cd9e719d19ad
5445fe0e8423d3097544b07671c9ec414ecf2e36 ef6b5439c536476bf90e93bad12ddd99fd4b338f9b85bc1fe18a28a02e3a566e
5abf7fd60d791f18920a868e6bcc2740e7cb5bd8 bafdec3acd00dca9c1ce23844dc1671034c9a38f995d281e0bb3f9204966fe76
5ff68df827c9e24cd34e21a2aea3ecd7fce15b70 41c4d5d9c60389108bf183bab3552119682e1045740cf0e09b78faae6b03281e
656015c3ca26bdac8156d9d0c2199853298b0e94 ef2c2de8599c444875406ecbbef6440738b29b38d6442a840c8419d947eb90ac
669686b761d91f6da4ad29f87b29ec280b346627 5ae09b1e9c100619dd6777c9355c88c74008c26556f1aa4ea38f24569faa48fc
674b6e10b393d9bcdaf6757be644293f5e24b534 432fbc002105668199221cd142caf5ff0016d5d6c6b7d9b0fde246fa5ed97f7a
6967246ca02724134be285bf0d261026566ea154 f5b938d11feffbc2d2366efeff8c8c13079d1a21bd5e62fb1f42c4031cd9329d
6a9e4d392c48d4593ab3bb8b7131a68ecdda600a ee5c32e617af87c88c62ce40449bcab7205f1c8383efe27e9544358bba8868c0
6e220b25a07b661fd3cb1b18ad5704e319b0a4c7 32dcefdba8d9372306a5c8c2d9e96b2950ada7849ea82638453e7ea1fedb8431
74c8a75cb93536838ab30c367d7eae0c6ecbe98c c71dd21bc69058aa9fc111b6b2f8481572485acd8402e723353bd57794aa32de
7a6c77f8115390678a894a84bbcee691a9adda43 e2af133a2c4f9152baa37b79836b94f9a5926359751a3b3b71ccac18b6a85637
7f60b3138adcbdf0f2d149302d3994d90bc6ee90 6a19f12ae60731dd382994f63796f7a9c142924a939d4a8bd4b1bc8f186d0d9c
87297d45e78abf34b321b0ecfbee58e297ebf3f6 33e329cc643d66f8a30304977c80c80fdb08c0d01a485e3d5187dd613354d3d5
8b2211fc8da104983e2c1098bed11de3bc1f1262 6d469cf4f393eb4f6882e03f90852e3d629690e9387b16df550b66e596b91518
92dc9dd29c34241ef3b6234d50dea7a396324246 b30ef708b1ee6a42e4232e97a60639480af586b35ecf7d1966e59cd7f969441f
93139cbf33508e3c69033b8aa09f12eb48f27b72 c183db4c6567451714a4764c5875cf8f7a62fd015f843217ac415fe6b885ddff
93bdc021e212ac15970f020bb1707f09de2bbda5 d87d4dcabd666586a7ce43d8d785c2815eedbb9fae368eccaf4d6627e07d26bd
a52b78dc1feed6a0f25d3524848f87a89965e6c4 5aff7e6c5528c1cd47e469cd2dcbb721db71a7b99cd633866718db10afde52bb
a6e4d4b3d0a4f52c537615ba1b4982bcc8d265aa 2711a5159f5be4d64079a5324d5d736a44453079886e79ec88dfc38578163464
a78a1ea52b9e65118120cf00d588a8cc28dc1b82 2509db60e34b65342e921a44d7713c6ba7e677e76a227aa34f6447ec5f21bdae
6a431c88ad910f2bd35f1cd0df69ef6de7c205d8 e80c67872231239dbf77aba89802a49387beacbeaeffad66f1ca6a39bc3ef92e
b2f313d296b9f9627877763dab6a065e2e039585 3fec17c2113938cbdb04fe8f4064680fe39eddd58b2b4d0d18bb266e6589564d
967c9c44e6f483741144858eb1e794b2e01d38c9 e2f5aa7575e7239f6f3a5e3a9c3c41d50fb92dd4d41bb67411025be3735501d7
c1a9ea815b79dbc208dc1e07889d047c968d92b4 3e049edca36a70b2a9d9d073559cda14849d4a00bbecc781a6d0d79b4d563453
da931c71db368742084f00bb0eb7d2b70337b0dd 0e8d970d871f4081bf147b354afa665b01f2bfb75b0a64e311df4c94fc864403
fe528544b409a1bd2fa176f87a5264027b07e28f f2caa3456c1b9009485cba81f9f00366a2739e1d50b98695fc9b1cfe2bf7007c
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
    return hashlib.sha1(b'blob %d\0' % len(data) + data, usedforsecurity=False).hexdigest()


def stage(source, dest, expected, *, strong_pins=SHA256_PINS):
    source = source.resolve(strict=True)
    observed = {}
    for name, digest in expected.items():
        path = source / name
        if not path.is_relative_to(source) or path.resolve(strict=True) != path or not path.is_file():
            raise ValueError('Invalid source path: ' + name)
        data = bounded(path)
        strong = hashlib.sha256(data).hexdigest()
        if blob_id(data) != digest or strong_pins.get(digest) != strong:
            raise ValueError('Source fingerprint mismatch: ' + name)
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        observed[name] = strong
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
