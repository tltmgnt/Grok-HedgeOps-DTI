"""Exact bounded GF(2) intersection-zigzag persistence for graph snapshots."""
import argparse
from itertools import combinations
import json
from pathlib import Path

from tga_core import fingerprint, persistence, strict_equal
from tools import tga_prospective as io


class Basis:
    def __init__(self):
        self.rows = {}

    def reduce(self, vector, label=0):
        while vector:
            pivot = vector.bit_length()-1
            if pivot not in self.rows:
                break
            v, l = self.rows[pivot]
            vector ^= v
            label ^= l
        return vector, label

    def add(self, vector, label=0):
        v,l = self.reduce(vector,label)
        if v:
            self.rows[v.bit_length()-1] = (v,l)
        return bool(v)


def kernel(columns):
    basis = Basis()
    out = []
    for j,c in enumerate(columns):
        v,l = basis.reduce(c,1<<j)
        if v:
            basis.rows[v.bit_length()-1] = (v,l)
        else:
            out.append(l)
    return out


def homology(n, edges, mask, dim):
    selected = [i for i in range(len(edges)) if mask>>i&1]
    basis = Basis()
    if dim == 0:
        for i in selected:
            a,b = edges[i]
            basis.add((1<<a)|(1<<b))
        cycles = [1<<i for i in range(n)]
    else:
        positions = {e:i for i,e in enumerate(edges)}
        for triangle in combinations(range(n),3):
            boundary = sum(1<<positions[e] for e in combinations(triangle,2))
            if boundary & mask == boundary:
                basis.add(boundary)
        incidence = [(1<<edges[i][0])|(1<<edges[i][1]) for i in selected]
        cycles = [sum(1<<i for j,i in enumerate(selected) if v>>j&1) for v in kernel(incidence)]
    reps = []
    for c in cycles:
        if basis.add(c,1<<len(reps)):
            reps.append(c)
    return reps,basis


def inclusion(source, target):
    out = []
    for c in source[0]:
        v,l = target[1].reduce(c)
        if v:
            raise ValueError('Inclusion did not map a cycle to homology')
        out.append(l)
    return out


def generalized_rank(dims, arrows, start, end):
    """Rank of limit -> colimit on a connected subdiagram."""
    offsets = {}
    total = 0
    for i in range(start,end+1):
        offsets[i] = total
        total += dims[i]
    constraints = [0]*total
    relations = Basis()
    shift = 0
    for source,target,cols in arrows:
        if not (start <= source <= end and start <= target <= end):
            continue
        for j in range(dims[target]):
            constraints[offsets[target]+j] ^= 1<<(shift+j)
        for j,c in enumerate(cols):
            constraints[offsets[source]+j] ^= c<<shift
            relations.add((1<<(offsets[source]+j)) ^ (c<<offsets[target]))
        shift += dims[target]
    before = len(relations.rows)
    first_mask = (1<<dims[start])-1
    for v in kernel(constraints):
        relations.add(v & first_mask)
    return len(relations.rows)-before


def decompose(dims, arrows):
    n = len(dims)
    ranks = {(i,j):generalized_rank(dims,arrows,i,j) for i in range(n) for j in range(i,n)}
    bars = []
    for i in range(n):
        for j in range(i,n):
            count = ranks[i,j]-ranks.get((i-1,j),0)-ranks.get((i,j+1),0)+ranks.get((i-1,j+1),0)
            if count<0:
                raise ValueError('Negative interval multiplicity')
            if count:
                bars.append({'start':i,'end':j,'multiplicity':count})
    for (i,j),r in ranks.items():
        if r != sum(b['multiplicity'] for b in bars if b['start']<=i and j<=b['end']):
            raise ValueError('Interval reconstruction mismatch')
    if any(ranks[i,i]!=d for i,d in enumerate(dims)):
        raise ValueError('Dimension mismatch')
    return {'dimensions':dims,'arrows':[{'source':a,'target':b,'columns':c} for a,b,c in arrows],
            'intervals':bars,'generalized_ranks':[[i,j,r] for (i,j),r in ranks.items()]}


def analyze(request):
    io.keys(request,'vertices threshold frames')
    vertices,threshold,frames = (request[k] for k in ('vertices','threshold','frames'))
    if not isinstance(vertices,list) or not 1<=len(vertices)<=8 or any(not io.ident(v) for v in vertices) or len(set(vertices))!=len(vertices):
        raise ValueError('Expected 1–8 fixed unique vertex IDs')
    if not io.integer(threshold,0,1000) or not isinstance(frames,list) or not 1<=len(frames)<=8:
        raise ValueError('Invalid threshold or frame count')
    n = len(vertices)
    edges = list(combinations(range(n),2))
    masks,nodes = [],[]
    last = None
    for f in frames:
        io.keys(f,'at known_at matrix')
        at,known = io.stamp(f['at']),io.stamp(f['known_at'])
        if known>at or (last is not None and at<=last):
            raise ValueError('Invalid observation chronology')
        if persistence._validate(f['matrix'])[0]!=n:
            raise ValueError('Vertex count changed')
        mask = sum(1<<i for i,(a,b) in enumerate(edges) if f['matrix'][a][b]<=threshold)
        if masks:
            masks.append(masks[-1]&mask)
            nodes.append({'kind':'intersection','between':[nodes[-1]['at'],f['at']]})
        masks.append(mask)
        nodes.append({'kind':'snapshot','at':f['at'],'frame_sha256':fingerprint(f)})
        last = at
    result = {}
    for dim in (0,1):
        spaces = [homology(n,edges,mask,dim) for mask in masks]
        arrows = [(i,j,inclusion(spaces[i],spaces[j])) for i in range(1,len(masks),2) for j in (i-1,i+1)]
        result['h'+str(dim)] = decompose([len(s[0]) for s in spaces],arrows)
    report = {'schema':'tga-zigzag/1','request_sha256':fingerprint(request),'threshold':threshold,
              'nodes':nodes,'homology':result,'timestamps_authenticated':False,
              'scope':'Finite intersection zigzag of flag complexes over F2; synthetic bridge nodes, no continuous-time or causal inference',
              'execution_authorized':False,'semantic_gaps_validated':False,'release_disposition':'HOLD'}
    return {'report':report,'sha256':fingerprint(report)}


def replay(request,submitted):
    if not strict_equal(submitted,analyze(request)):
        raise ValueError('Zigzag report mismatch')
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
        p.exit(1,'ZIGZAG_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
