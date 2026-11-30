"""Bounded filtration coarsening with a deterministic stability bound."""
import argparse
import json
from pathlib import Path

from tga_core import fingerprint, persistence, strict_equal
from tools import tga_prospective as io


def cover(levels, epsilon):
    """Minimum number of integer centers at fixed radius; zero is mandatory."""
    mapping = {w:0 for w in levels if w <= epsilon}
    rest = [w for w in levels if w > epsilon]
    while rest:
        group = [w for w in rest if w <= rest[0]+2*epsilon]
        center = (group[0]+group[-1])//2
        mapping.update((w,center) for w in group)
        rest = rest[len(group):]
    return mapping


def choose(levels, cap, target):
    """Minimum feasible radius for soft target, otherwise best level count at cap."""
    if len(set(cover(levels,cap).values())) > target:
        # Find the smallest radius achieving the best attainable level count.
        target = len(set(cover(levels,cap).values()))
    lo,hi = 0,cap
    while lo<hi:
        mid = (lo+hi)//2
        if len(set(cover(levels,mid).values())) <= target:
            hi = mid
        else:
            lo = mid+1
    return cover(levels,lo)


def count_bounds(bars, epsilon, threshold):
    """Count original intervals of lifetime strictly greater than threshold."""
    lengths = [b['death']-b['birth'] for b in bars if b['death'] is not None]
    essential = sum(b['death'] is None for b in bars)
    lower = essential+sum(d>threshold+2*epsilon for d in lengths)
    upper = None if threshold<2*epsilon else essential+sum(d>threshold-2*epsilon for d in lengths)
    return {'lower':lower,'upper':upper,'exact':lower==upper}


def analyze(request):
    io.keys(request,'matrix max_error_ticks target_levels long_duration_ticks resolve_count')
    matrix = request['matrix']
    _,levels = persistence._validate(matrix)
    cap,target,threshold,resolve = (request[k] for k in ('max_error_ticks','target_levels','long_duration_ticks','resolve_count'))
    if not io.integer(cap,0,1000) or not io.integer(target,1,32) or not io.integer(threshold,0,1000) or type(resolve) is not bool:
        raise ValueError('Invalid approximation parameters')
    mapping = choose(levels,cap,target)
    epsilon = max(abs(k-v) for k,v in mapping.items())
    coarsened = [[mapping[w] for w in row] for row in matrix]
    candidate = persistence.analyze(coarsened)
    bounds = count_bounds(candidate['report']['h1'],epsilon,threshold)
    attempt = {'mapping':[[k,mapping[k]] for k in levels], 'levels':len(set(mapping.values())),
               'error_ticks':epsilon,'long_h1_count':bounds,'report_sha256':candidate['sha256']}
    fallback = resolve and not bounds['exact']
    if fallback:
        result = persistence.analyze(matrix)
        final_error = 0
        bounds = count_bounds(result['report']['h1'],0,threshold)
    else:
        result,final_error = candidate,epsilon
    report = {'schema':'tga-multiresolution/1','request_sha256':fingerprint(request),
              'original_levels':len(levels),'attempt':attempt,'exact_fallback':fallback,
              'final_levels':len(result['report']['levels']),
              'target_met':len(result['report']['levels'])<=target,
              'bottleneck_upper_bound_ticks':final_error,'long_h1_count':bounds,
              'result':result,'scope':'Finite flag filtration stability; not empirical or semantic validity',
              'exact_original_barcode':final_error==0,'execution_authorized':False,
              'release_disposition':'HOLD','human_review_required':True}
    return {'report':report,'sha256':fingerprint(report)}


def replay(request,submitted):
    if not strict_equal(submitted,analyze(request)):
        raise ValueError('Multiresolution report mismatch')
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('request',type=Path)
    p.add_argument('--report',type=Path)
    a = p.parse_args()
    try:
        request = io.read(a.request)
        if a.report is None:
            print(json.dumps(analyze(request),sort_keys=True,indent=2,allow_nan=False))
        else:
            replay(request,io.read(a.report))
            print('REPLAY_PASS (advisory only; release HOLD)')
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:
        p.exit(1,'MULTIRESOLUTION_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
