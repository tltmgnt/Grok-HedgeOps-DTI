"""Unified offline review interface; epistemic diagnostics are not authority."""
import argparse
from pathlib import Path

from tga_core import calibration, dependence, information, robust, strict_equal, fingerprint
from tools import tga_review as legacy


def run(request, root=None):
    if not isinstance(request, dict) or len(legacy.canonical(request)) > legacy.MAX_INPUT:
        raise ValueError('Expected bounded request object')
    mode = request.get('mode')
    if mode in ('metadata', 'tect', 'structural', 'persistence'):
        result = legacy.run(request, root)
    elif root is not None:
        raise ValueError('Local root is only for legacy review modes')
    elif mode in ('information', 'calibration') and set(request) == {'mode', 'model'}:
        result = (information if mode == 'information' else calibration).analyze(request['model'])
    elif mode == 'robust' and set(request) == {'mode', 'scenarios'}:
        result = robust.analyze(request['scenarios'])
    elif mode == 'dependence' and set(request) == {'mode', 'model', 'groups'}:
        result = dependence.analyze(request['model'], request['groups'])
    elif mode == 'epistemic' and set(request) == {'mode', 'model', 'groups', 'scenarios'}:
        model, groups, scenarios = (request[k] for k in ('model', 'groups', 'scenarios'))
        calibrated = calibration.analyze(model)
        clustered = dependence.analyze(model, groups)
        planned = robust.analyze(scenarios)
        if set(model['priors']) != set(scenarios):
            raise ValueError('Calibration and scenario model identifiers must match')
        values = planned['report']['policy']['scenario_values']
        # Reweight the SAME shared robust policy, never optimize a new one or
        # remove a scenario because a historical forecast weight is low.
        weights = clustered['report']
        sensitivity = {label: sum(weights[label+'_model_weights'][k]*values[k]['net_bits']
                                  for k in sorted(values)) for label in ('naive', 'capped')}
        result = {'calibration': calibrated, 'dependence': clustered, 'robust': planned,
                  'shared_policy_weighted_net_bits': sensitivity,
                  'scenario_binding': 'Declared matching identifiers only; no semantic authentication',
                  'weighting_changes_policy': False}
    else:
        raise ValueError('Unknown mode or fields')
    report = {'schema': 'tga-unified-epistemic/1', 'mode': mode,
              'request_sha256': fingerprint(request), 'result': result,
              'release_disposition': 'HOLD', 'probabilities_validated': False,
              'mandatory_obligations_waived': False, 'promotion_authorized': False,
              'spending_authorized': False, 'execution_authorized': False,
              'human_review_required': True}
    packet = {'report': report, 'sha256': fingerprint(report)}
    if len(legacy.canonical(packet)) > legacy.MAX_REPORT:
        raise ValueError('Report exceeds size limit')
    return packet


def replay(request, submitted, root=None):
    if not strict_equal(submitted, run(request, root)):
        raise ValueError('Unified report mismatch')
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('run', 'replay'))
    parser.add_argument('path', type=Path)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--root', type=Path)
    args = parser.parse_args()
    try:
        request = legacy.read_json(args.path, legacy.MAX_INPUT)
        if args.operation == 'run' and args.report is None:
            print(legacy.canonical(run(request, args.root)).decode('utf-8'))
        elif args.operation == 'replay' and args.report is not None:
            replay(request, legacy.read_json(args.report, legacy.MAX_REPORT), args.root)
            print('REPLAY_PASS (advisory only; release HOLD)')
        else:
            raise ValueError('Use --report only for replay')
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        parser.exit(1, 'EPISTEMIC_REVIEW_FAIL: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
