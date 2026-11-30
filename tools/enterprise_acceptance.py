"""Manual scoped acceptance audit. Never grants commercial authorization."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import commercial_pilot as pilot
import commercial_review as review
import launch_readiness as launch
import offline_release as release

SUITES = {
    'test_commercial_pilot.py': 5, 'test_commercial_review.py': 6,
    'test_pilot_scope.py': 6, 'test_customer_demo.py': 6,
    'test_launch_readiness.py': 6, 'test_ip_inventory.py': 5,
    'test_offline_release.py': 6, 'test_operational_recovery.py': 6,
    'test_release_consolidation.py': 6, 'test_enterprise_acceptance.py': 4,
}
# Proposed preparation sequence, not a replacement for native commercial routes.
DEPENDENCIES = {
    'buyer_problem': (), 'full_installation': (), 'rights_and_privacy': (),
    'cost_and_capacity': (), 'willingness_to_pay': ('buyer_problem',),
    'independent_review': ('full_installation',),
    'signed_scope': ('willingness_to_pay', 'rights_and_privacy', 'cost_and_capacity'),
    'operator_approval': ('signed_scope', 'independent_review'),
    'accepted_delivery': ('operator_approval',),
    'collected_revenue': ('accepted_delivery',),
    'realized_margin': ('collected_revenue', 'cost_and_capacity'),
}


def require_pass(result, expected):
    if (result.testsRun != expected or not result.wasSuccessful() or result.skipped
            or result.expectedFailures or result.unexpectedSuccesses):
        raise ValueError('Scoped suite incomplete or failed')


def run_tests(mathos_root, stream):
    rows = []
    with patch.dict(os.environ, {'MATHOS_CHECKOUT': str(mathos_root.resolve())}):
        for filename, expected in SUITES.items():
            suite = unittest.TestLoader().discover(str(pilot.ROOT / 'tests'), pattern=filename)
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
            require_pass(result, expected)
            rows.append({'suite': filename, 'passed': result.testsRun, 'skipped': 0})
    return rows


def preparation():
    criteria = {**launch.GATES, **launch.AFTER_APPROVAL}
    if set(criteria) != set(DEPENDENCIES):
        raise ValueError('Preparation criteria drift')
    return [{'id': key, 'criterion': criteria[key], 'state': 'UNVERIFIED',
             'prerequisites': list(deps), 'next': 'WAIT' if deps else 'MANUAL_EVIDENCE'}
            for key, deps in DEPENDENCIES.items()]


def audit(mathos_root, archive, stream):
    if not release.verify(archive, mathos_root):
        raise ValueError('Synthetic release mismatch')
    suites = run_tests(mathos_root, stream)
    native = review.build(mathos_root)['report']
    report = {'schema': 'enterprise-acceptance/1', 'kind': 'SYNTHETIC_ONLY',
              'release_sha256': hashlib.sha256(release.build(mathos_root)).hexdigest(),
              'suites': suites, 'scoped_tests_passed': sum(x['passed'] for x in suites),
              'preparation': preparation(), 'native_routes': native['routes'],
              'native_common_obligations': native['common_obligations'],
              'native_minimal_blocking_sets': native['minimal_blocking_sets'],
              'commercial_gates_closed': 0, 'launch_disposition': 'HOLD',
              'launch_authorized': False, 'spending_authorized': False,
              'payment_authorized': False, 'outreach_authorized': False,
              'scope': 'Scoped local regression and synthetic release only; no full install or external evidence authenticated.'}
    return {'report': report, 'sha256': pilot.digest(report)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mathos', required=True, type=Path)
    p.add_argument('--archive', required=True, type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(audit(args.mathos, args.archive, sys.stderr), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        p.exit(1, 'ACCEPTANCE_FAIL: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
