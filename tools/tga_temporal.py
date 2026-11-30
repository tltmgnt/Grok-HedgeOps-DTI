"""Longitudinal snapshot rank monitoring; not zigzag persistence or causal inference."""
import argparse
from itertools import combinations_with_replacement
import json
from pathlib import Path

from tga_core import fingerprint, persistence, strict_equal
from tools import tga_prospective as io, tga_stream


def rank(bars, s, t):
    return sum(b['birth'] <= s and (b['death'] is None or t < b['death']) for b in bars)


def change(a, b, dim):
    """Maximum absolute rank difference, including a deterministic witness."""
    levels = sorted(set(a['levels']) | set(b['levels']))
    best = {'distance': 0, 'witness': None}
    for s,t in combinations_with_replacement(levels,2):
        x,y = rank(a[dim],s,t),rank(b[dim],s,t)
        if abs(x-y) > best['distance']:
            best = {'distance':abs(x-y),'witness':{'s':s,'t':t,'before':x,'after':y}}
    return best


def analyze(request):
    io.keys(request,'policy frames')
    p,frames = request['policy'],request['frames']
    io.keys(p,'vertices query_birth query_death min_rank change_threshold verify_exact')
    vertices = p['vertices']
    if not isinstance(vertices,list) or not 1<=len(vertices)<=16 or any(not io.ident(v) for v in vertices) or len(set(vertices))!=len(vertices):
        raise ValueError('Require fixed ordered vertex identifiers')
    s,t,k,h = (p[x] for x in ('query_birth','query_death','min_rank','change_threshold'))
    if not io.integer(s,0,1000) or not io.integer(t,s,1000) or not io.integer(k,1,120) or not io.integer(h,1,120) or type(p['verify_exact']) is not bool:
        raise ValueError('Invalid monitoring policy')
    if not isinstance(frames,list) or not 1<=len(frames)<=64:
        raise ValueError('Expected 1–64 snapshots')
    stream = tga_stream.Stream()
    previous, previous_at, previous_matrix = None,None,None
    policy_sha = fingerprint(p)
    head = policy_sha
    rows, episodes = [],[]
    for f in frames:
        io.keys(f,'at known_at matrix')
        at,known = io.stamp(f['at']),io.stamp(f['known_at'])
        if known>at or (previous_at is not None and at<=previous_at):
            raise ValueError('Future availability or non-increasing observation time')
        n,_ = persistence._validate(f['matrix'])
        if n!=len(vertices):
            raise ValueError('Vertex set size changed')
        result = stream.update(f['matrix'])['result']
        if p['verify_exact'] and not strict_equal(result,persistence.analyze(f['matrix'])):
            raise ValueError('Exact crosscheck failed')
        current = result['report']
        q = rank(current['h1'],s,t)
        active = q>=k
        diffs = None if previous is None else {dim:change(previous,current,dim) for dim in ('h0','h1')}
        changed = None if previous is None else sum(f['matrix'][i][j]!=previous_matrix[i][j] for i in range(n) for j in range(i+1,n))
        row = {'at':f['at'],'frame_sha256':fingerprint(f),'persistence_sha256':result['sha256'],
               'previous_sha256':head,'h1_query_rank':q,'condition_met':active,'rank_change':diffs,
               'changed_edges':changed,'change_alert':None if diffs is None else any(v['distance']>=h for v in diffs.values())}
        head = fingerprint(row)
        rows.append({'record':row,'sha256':head})
        if active:
            if not episodes or episodes[-1]['first_observed_clear_at'] is not None:
                episodes.append({'first_observed_at':f['at'],'last_observed_at':f['at'],'observations':0,'first_observed_clear_at':None})
            episodes[-1]['last_observed_at'] = f['at']
            episodes[-1]['observations'] += 1
        elif episodes and episodes[-1]['first_observed_clear_at'] is None:
            episodes[-1]['first_observed_clear_at'] = f['at']
        previous,previous_at,previous_matrix = current,at,f['matrix']
    report = {'schema':'tga-temporal/1','policy_sha256':policy_sha,'request_sha256':fingerprint(request),
              'chain_head_sha256':head,'records':rows,'observed_episodes':episodes,
              'exact_crosscheck':'PASS' if p['verify_exact'] else 'NOT_RUN',
              'scope':'Snapshot rank changes and consecutive observed conditions; no class tracking or continuous-time inference',
              'timestamps_authenticated':False,'semantic_gaps_validated':False,'execution_authorized':False,
              'release_disposition':'HOLD','human_review_required':True}
    return {'report':report,'sha256':fingerprint(report)}


def replay(request,submitted):
    if not strict_equal(submitted,analyze(request)):
        raise ValueError('Temporal report mismatch')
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
        p.exit(1,'TEMPORAL_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
