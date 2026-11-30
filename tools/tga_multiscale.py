"""Finite time/scale zigzag grid and rectangular generalized ranks over GF(2)."""
import argparse
from itertools import combinations
import json
from pathlib import Path

from tga_core import fingerprint, persistence, strict_equal
from tools import tga_prospective as io, tga_zigzag as z


def apply(columns, vector):
    out = 0
    for j,c in enumerate(columns):
        if vector>>j&1:
            out ^= c
    return out


def check_squares(dims, maps):
    count = 0
    for a in range(len(dims)-1):
        for j in range(len(dims[a])-1):
            s,t = (j,j+1) if j%2 else (j+1,j)
            low = maps[((a,s),(a,t))]
            high = maps[((a+1,s),(a+1,t))]
            vs = maps[((a,s),(a+1,s))]
            vt = maps[((a,t),(a+1,t))]
            if [apply(vt,c) for c in low] != [apply(high,c) for c in vs]:
                raise ValueError('Noncommuting time-scale square')
            count += 1
    return count


def rectangle_rank(dims, maps, a,b,i,j):
    nodes = [(k,l) for k in range(a,b+1) for l in range(i,j+1)]
    index = {v:k for k,v in enumerate(nodes)}
    arrows = [(index[s],index[t],cols) for (s,t),cols in maps.items() if s in index and t in index]
    return z.generalized_rank([dims[k][l] for k,l in nodes],arrows,0,len(nodes)-1)


def grid_report(spaces):
    dims = [[len(s[0]) for s in row] for row in spaces]
    levels,width = len(dims),len(dims[0])
    maps = {}
    for a in range(levels):
        for j in range(1,width,2):
            for t in (j-1,j+1):
                maps[((a,j),(a,t))] = z.inclusion(spaces[a][j],spaces[a][t])
    for a in range(levels-1):
        for j in range(width):
            maps[((a,j),(a+1,j))] = z.inclusion(spaces[a][j],spaces[a+1][j])
    squares = check_squares(dims,maps)
    ranks = {(a,b,i,j):rectangle_rank(dims,maps,a,b,i,j)
             for a in range(levels) for b in range(a,levels)
             for i in range(width) for j in range(i,width)}
    for (a,b,i,j),r in ranks.items():
        if a==b and i==j and r!=dims[a][i]:
            raise ValueError('Grid singleton dimension mismatch')
        for sub in ((a+1,b,i,j),(a,b-1,i,j),(a,b,i+1,j),(a,b,i,j-1)):
            if sub in ranks and r>ranks[sub]:
                raise ValueError('Rectangle rank monotonicity mismatch')
    slices = []
    for a in range(levels):
        bars = []
        for i in range(width):
            for j in range(i,width):
                count = ranks[a,a,i,j]-ranks.get((a,a,i-1,j),0)-ranks.get((a,a,i,j+1),0)+ranks.get((a,a,i-1,j+1),0)
                if count<0:
                    raise ValueError('Negative slice interval multiplicity')
                if count:
                    bars.append({'start':i,'end':j,'multiplicity':count})
        for i in range(width):
            for j in range(i,width):
                if ranks[a,a,i,j]!=sum(v['multiplicity'] for v in bars if v['start']<=i and j<=v['end']):
                    raise ValueError('Slice reconstruction mismatch')
        slices.append(bars)
    return {'dimensions':dims,'maps':[{'source':list(s),'target':list(t),'columns':v} for (s,t),v in maps.items()],
            'commuting_squares_checked':squares,'rectangle_ranks':[[*k,v] for k,v in ranks.items()],
            'slice_intervals':slices}


def analyze(request):
    io.keys(request,'vertices thresholds frames')
    vertices,thresholds,frames = (request[k] for k in ('vertices','thresholds','frames'))
    if not isinstance(vertices,list) or not 1<=len(vertices)<=8 or any(not io.ident(v) for v in vertices) or len(set(vertices))!=len(vertices):
        raise ValueError('Expected 1–8 fixed unique vertex IDs')
    if not isinstance(thresholds,list) or not 1<=len(thresholds)<=4 or any(not io.integer(t,0,1000) for t in thresholds) or thresholds!=sorted(set(thresholds)):
        raise ValueError('Expected 1–4 strictly increasing thresholds')
    if not isinstance(frames,list) or not 1<=len(frames)<=8:
        raise ValueError('Expected 1–8 snapshots')
    n = len(vertices)
    edges = list(combinations(range(n),2))
    nodes = []
    last = None
    for f in frames:
        io.keys(f,'at known_at matrix')
        at,known = io.stamp(f['at']),io.stamp(f['known_at'])
        if known>at or (last is not None and at<=last):
            raise ValueError('Invalid observation chronology')
        if persistence._validate(f['matrix'])[0]!=n:
            raise ValueError('Vertex count changed')
        if nodes:
            nodes.append({'kind':'intersection','between':[nodes[-1]['at'],f['at']]})
        nodes.append({'kind':'snapshot','at':f['at'],'frame_sha256':fingerprint(f)})
        last = at
    masks = []
    for t in thresholds:
        row = []
        for f in frames:
            m = f['matrix']
            mask = sum(1<<i for i,(a,b) in enumerate(edges) if m[a][b]<=t)
            if row:
                row.append(row[-1]&mask)
            row.append(mask)
        masks.append(row)
    homology = {f'h{d}':grid_report([[z.homology(n,edges,m,d) for m in row] for row in masks]) for d in (0,1)}
    report = {'schema':'tga-multiscale/1','request_sha256':fingerprint(request),'thresholds':thresholds,
              'nodes':nodes,'homology':homology,'rectangle_index_order':['scale_start','scale_end','node_start','node_end','rank'],
              'scope':'Finite sampled time-scale grid; rectangular generalized ranks, not a complete multiparameter invariant',
              'timestamps_authenticated':False,'semantic_gaps_validated':False,'execution_authorized':False,'release_disposition':'HOLD'}
    packet = {'report':report,'sha256':fingerprint(report)}
    if len(json.dumps(packet,indent=2,sort_keys=True,allow_nan=False).encode())+1>io.MAX_BYTES:
        raise ValueError('Report exceeds replay byte limit')
    return packet


def replay(request,submitted):
    if not strict_equal(submitted,analyze(request)):
        raise ValueError('Multiscale report mismatch')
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
        p.exit(1,'MULTISCALE_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
