"""Consolidated pinned TGA verification; earlier profiles remain unchanged."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from tools.tga_candidate_verify import checked, execute, sha, canonical, ARCHIVE_SHA

PINS = dict(line.split() for line in '''
evidence_tect/check.py 75bb4381446630c00b078a025d61c3934a91bf20
pea_assurance/__init__.py ea285edd5027ca97962230b9995233da464fad51
pea_assurance/measurement.py a707f3e4a9ceaf07fea7d40d7b3d56490726cdb3
tests/test_tga_benchmark.py 5011312bac1fc072e73fc9f33e32c3551b89a9d9
tests/test_tga_bitset.py dbdade3048dca063507f2c08d438eca3ce6f45db
tests/test_tga_calibration.py 6e86480c0793552ef1a09ca0b24d54a7d396f91a
tests/test_tga_candidate_verify.py f639083313c84b6545adaaa3fe7e4505f169ab49
tests/test_tga_core.py 02ccbabbee65abebc62623811e5e42cd4347f125
tests/test_tga_counterfactual.py e07a517aa926802aa0ad5f770e2c2fdc6b9313ff
tests/test_tga_dependence.py 2ad211991abb137676f62c87080fc74234408572
tests/test_tga_dynamic.py f54d741a849f1b940203e8c4d920ca9180ba5595
tests/test_tga_epistemic.py 7bc781aa64c60f87b248f418726d854924672626
tests/test_tga_hardening.py d8d470fcdf9a010ca35bfb315cbd96d46b9029c4
tests/test_tga_information.py 2bd09540efa7ee11e45a5a4f28bd4f3ba95775b1
tests/test_tga_inspect.py 37ed51f9fefbedf10b68285d16d51500df1a933e
tests/test_tga_integration.py f6323eb5b2ac5e6b9f2a8beb1b1baf24917f479b
tests/test_tga_optimization.py 93965b52598ede86b94664cd4c12f7608ce63f37
tests/test_tga_persistence.py c9943e8b1134d243e482bcce0789c564e888682b
tests/test_tga_platform.py 3f719bc46c079b3af42cde79a0cad2e6b01c8bb9
tests/test_tga_provenance.py c91ef649443ff46c20b560ef1c63e883e6436692
tests/test_tga_qualification.py b15d84539690ef24ba7aaef72c4b49c6ceea59c7
tests/test_tga_resilience.py 4f1b29b9588dd789314b3264ef15bf05ecd1eca6
tests/test_tga_review.py 598f2109676bb7c1c00fbc6adba651bdd7088729
tests/test_tga_robust.py 334d22939dfd6505550dbbc09310017f51e5e53e
tests/test_tga_structural.py 81aadabe6bd42cf13d13b5d0492881815480bf81
tga_core/__init__.py c6d8bbc1241a41b859ef4359d2e0e7ce81756942
tga_core/bitset.py 6bfd7d5474241fadaea86952ed3f0da117e5be88
tga_core/calibration.py 59a0c8b19d1d201bc45a3ba2d781439b6d1ad1f3
tga_core/dependence.py fb296e1a7390bb09227b032b30be4158a88a4a56
tga_core/dynamic.py 259f301c9663c6ddeee77d457d554e16e7d06b0e
tga_core/information.py c47f339eff6b5a99dff5ae2cd1874482f7dd872d
tga_core/optimization.py 5838448b8b8dd0d3c76bcbce8bb4c199253fc52c
tga_core/persistence.py 05ca84b3a0092ab61e8a18e9f824e88f2bb3f3a3
tga_core/provenance.py 011b9e0a671ce2e4b76af894a4030de8949f1d4c
tga_core/robust.py 6910f7d325c3377c6445957c7efbc1d319d7f743
tga_core/structural.py fa6a09c60b93e026ad788f2f7f1c8d75bf4db9e0
tools/tga_benchmark.py 8150d833ad6ecfbff70cfc0d310a90685369db34
tools/tga_candidate_verify.py f7fb48cf5b6a138fb920dc44b2f6c8aad5475d1a
tools/tga_compare.py 0b94b48b64e4d41d0c8541c881148ee9976a4c6f
tools/tga_counterfactual.py a8ec0fe7c0bffffbb3b296f4648dd8442b45bba7
tools/tga_epistemic.py 6506937e9d2e4113a6e45d1805fe99057d93654a
tools/tga_epistemic_verify.py a5223343eddd1aa93298802c58b44a33cd674f3f
tools/tga_inspect.py 276d7d2e5f0b440cee27c101368ce395ef144886
tools/tga_platform.py b459eb5690c2051c3b9efa6c71e66e799e801904
tools/tga_qualification.py 8750c7e56efe4d69a437e9fd940713a6e21e9a76
tools/tga_resilience.py 90c5b0bc768d3f4fd2258f6271d14c3a5f24ec18
tools/tga_review.py c2fe39d4114082a951718a7ca1040a13b125d3ba
'''.strip().splitlines())
EXPECTED_TESTS = 129


def audit(source, stream=sys.stderr):
    source = Path(source).resolve(strict=True)
    observed = {}
    with tempfile.TemporaryDirectory(prefix='tga-platform-') as tmp:
        root = Path(tmp)
        for name, pin in sorted(PINS.items()):
            path = (source / name).resolve(strict=True)
            if not path.is_relative_to(source) or not path.is_file():
                raise ValueError('Invalid source path: ' + name)
            data = checked(path, pin)
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            observed[name] = sha(data)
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
    report = {'schema': 'tga-platform-verification/1', 'python': sys.version.split()[0],
              'source_sha256': observed, 'scoped_tests_passed': EXPECTED_TESTS,
              'tect_selftest': 'PASS', 'synthetic_archive_sha256': archive,
              'full_repository_verified': False, 'native_checkout_verified': False,
              'independent_validation': False, 'release_disposition': 'HOLD',
              'execution_authorized': False, 'deployment_authorized': False}
    return {'report': report, 'sha256': sha(canonical(report))}


if __name__ == '__main__':
    try:
        print(json.dumps(audit(Path(__file__).resolve().parents[1]), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        raise SystemExit('PLATFORM_VERIFICATION_FAIL: ' + str(exc)) from None
