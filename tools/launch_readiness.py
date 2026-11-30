"""Offline audit of the three published synthetic pilot artifacts; no launch authority."""
import argparse
import hashlib
import json
from pathlib import Path

import commercial_pilot as pilot
import commercial_review as review
import pilot_scope as scope
import customer_demo as demo

FILES = ('review.json', 'pilot-scenario.json', 'customer-demo.html')
GATES = {
    'buyer_problem': 'Three to five interviews; at least one specific problem and buyer role documented',
    'willingness_to_pay': 'At least one buyer requests a scoped proposal at an explicit price',
    'full_installation': 'Trusted full-checkout installation and applicable regression evidence',
    'rights_and_privacy': 'Input rights, license/NOTICE, confidentiality and isolation reviewed',
    'cost_and_capacity': 'Measured delivery time and costs; agreed ceiling and capacity',
    'independent_review': 'Attributable independent technical review',
    'signed_scope': 'Written scope, acceptance, price, payment and refund terms',
    'operator_approval': 'Explicit operator approval before delivery, spending or collection',
}
AFTER_APPROVAL = {
    'accepted_delivery': 'Customer confirms agreed artifacts and limitations received',
    'collected_revenue': 'Reconciled collection less refunds and fees; not a quote or invoice',
    'realized_margin': 'Actual revenue less labor, compute, fees, overhead and obligations',
}


def audit(directory, mathos_root):
    directory = Path(directory)
    raw = {name: pilot.read_bounded(directory / name) for name in FILES}
    return audit_bytes(raw, mathos_root)


def audit_bytes(raw, mathos_root):
    """Reconstruct independently; no caller-supplied trusted expected values."""
    if set(raw) != set(FILES) or any(type(data) is not bytes or len(data) > pilot.MAX_BYTES for data in raw.values()):
        raise ValueError('Expected three bounded artifact byte strings')
    packet = json.loads(raw[FILES[0]], object_pairs_hook=pilot.unique)
    scenario = json.loads(raw[FILES[1]], object_pairs_hook=pilot.unique)
    expected_review, expected_scenario, page = demo.build_bundle(mathos_root)
    if pilot.canonical(packet) != pilot.canonical(expected_review):
        raise ValueError('Review packet mismatch')
    if pilot.canonical(scenario) != pilot.canonical(expected_scenario):
        raise ValueError('Default pilot scenario mismatch')
    if raw[FILES[2]] != (page + '\n').encode('utf-8'):
        raise ValueError('Customer demonstration mismatch')
    report = {'schema': 'launch-audit/1', 'kind': 'SYNTHETIC_ONLY',
              'artifacts': {name: hashlib.sha256(raw[name]).hexdigest() for name in FILES},
              'artifact_checks': 'PASS', 'launch_disposition': 'HOLD',
              'before_pilot': {k: {'state': 'UNVERIFIED', 'criterion': v} for k, v in GATES.items()},
              'after_approval': {k: {'state': 'UNVERIFIED', 'criterion': v} for k, v in AFTER_APPROVAL.items()},
              'commercial_gates_closed': 0, 'revenue_verified': False,
              'launch_authorized': False, 'spending_authorized': False,
              'payment_authorized': False, 'outreach_authorized': False,
              'scope': 'Synthetic artifact consistency only. No external evidence authenticated.'}
    return {'report': report, 'sha256': pilot.digest(report)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mathos', required=True, type=Path)
    p.add_argument('--artifacts', required=True, type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(audit(args.artifacts, args.mathos), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        p.exit(1, 'AUDIT_FAIL: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
