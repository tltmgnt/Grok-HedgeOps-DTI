"""One offline interface for eleven analysis modes; never release authority."""
import argparse
from pathlib import Path

from tga_core import fingerprint, strict_equal
from tools import tga_counterfactual, tga_epistemic, tga_resilience, tga_review as io

MODES = ('metadata', 'tect', 'structural', 'persistence', 'information',
         'robust', 'calibration', 'dependence', 'epistemic', 'counterfactual', 'resilience')


def run(request, root=None):
    if not isinstance(request, dict) or len(io.canonical(request)) > io.MAX_INPUT:
        raise ValueError('Expected bounded platform request')
    mode = request.get('mode')
    if mode not in MODES:
        raise ValueError('Unknown platform mode')
    if mode in ('counterfactual', 'resilience'):
        if set(request) != {'mode', 'request'} or not isinstance(request['request'], dict):
            raise ValueError('Expected mode and nested request')
        nested = request['request']
        review = nested.get('review')
        needs_root = isinstance(review, dict) and review.get('mode') == 'tect'
        engine = tga_counterfactual if mode == 'counterfactual' else tga_resilience
    else:
        nested, needs_root, engine = request, mode == 'tect', tga_epistemic
    if (root is not None) != needs_root:
        raise ValueError('Trusted local root required only for TECT review')
    result = engine.analyze(nested, root) if mode in ('counterfactual', 'resilience') else engine.run(nested, root)
    report = {'schema': 'tga-platform/1', 'mode': mode, 'request_sha256': fingerprint(request),
              'result': result, 'release_disposition': 'HOLD', 'independent_validation': False,
              'mandatory_obligations_waived': False, 'execution_authorized': False,
              'spending_authorized': False, 'promotion_authorized': False,
              'deployment_authorized': False, 'human_review_required': True}
    packet = {'report': report, 'sha256': fingerprint(report)}
    if len(io.canonical(packet)) > io.MAX_REPORT:
        raise ValueError('Platform report exceeds size limit')
    return packet


def replay(request, submitted, root=None):
    if not strict_equal(submitted, run(request, root)):
        raise ValueError('Platform report mismatch')
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation', choices=('run', 'replay'))
    p.add_argument('request', type=Path)
    p.add_argument('--report', type=Path)
    p.add_argument('--root', type=Path)
    args = p.parse_args()
    try:
        request = io.read_json(args.request, io.MAX_INPUT)
        if args.operation == 'run' and args.report is None:
            print(io.canonical(run(request, args.root)).decode())
        elif args.operation == 'replay' and args.report is not None:
            replay(request, io.read_json(args.report, io.MAX_REPORT), args.root)
            print('REPLAY_PASS (advisory only; release HOLD)')
        else:
            raise ValueError('Use --report only for replay')
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        p.exit(1, 'PLATFORM_FAIL: '+str(exc)+'\n')


if __name__ == '__main__':
    main()
