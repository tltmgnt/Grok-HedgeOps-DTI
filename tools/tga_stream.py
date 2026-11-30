"""Bounded in-memory persistence streaming with exact prefix and rank reuse."""
import argparse
from itertools import combinations
import json
from pathlib import Path

from tga_core import fingerprint, persistence, strict_equal
from tools import tga_prospective as io

MAX_FRAMES = 64


class Stream:
    def __init__(self):
        self._n = None
        self._order = ()
        self._columns = ()
        self._ranks = {}

    def update(self, matrix):
        n, levels = persistence._validate(matrix)
        edges = list(combinations(range(n), 2))
        triangles = list(combinations(range(n), 3))
        def weight(s):
            return max((matrix[i][j] for i,j in combinations(s,2)), default=0)
        order = tuple(sorted([(0,(i,)) for i in range(n)] +
                             [(weight(s),s) for s in edges+triangles],
                             key=lambda v:(v[0],len(v[1]),v[1])))
        prefix = 0
        if self._n == n:
            for a,b in zip(self._order,order):
                if a != b:
                    break
                prefix += 1
        index = {s:i for i,(_,s) in enumerate(order)}
        columns = list(self._columns[:prefix])
        reduced = {c.bit_length()-1:c for c in columns if c}
        for _,s in order[prefix:]:
            c = 0 if len(s)==1 else sum(1<<index[f] for f in combinations(s,len(s)-1))
            while c and c.bit_length()-1 in reduced:
                c ^= reduced[c.bit_length()-1]
            if c:
                reduced[c.bit_length()-1] = c
            columns.append(c)
        bars,zero,paired = [[],[]],[0,0],set()
        for j,c in enumerate(columns):
            if not c:
                continue
            i = c.bit_length()-1
            paired.add(i)
            birth,s = order[i]
            death = order[j][0]
            dim = len(s)-1
            if dim<2:
                if birth==death:
                    zero[dim]+=1
                else:
                    bars[dim].append({'birth':birth,'death':death})
        for i,c in enumerate(columns):
            birth,s = order[i]
            if not c and i not in paired and len(s)<=2:
                bars[len(s)-1].append({'birth':birth,'death':None})
        for rows in bars:
            rows.sort(key=lambda r:(r['birth'],r['death'] is None,r['death'] or 0))

        # Cache rank invariants by exact edge masks, NOT by numeric thresholds.
        # Same vertex set size and masks determine the flag complexes and maps.
        edge_index = {e:i for i,e in enumerate(edges)}
        triangle_masks = [sum(1<<edge_index[e] for e in combinations(s,2)) for s in triangles]
        masks = {t:sum(1<<i for i,e in enumerate(edges) if weight(e)<=t) for t in levels}
        local, ranks = {}, {}
        previous = self._ranks if self._n==n else {}
        reused = 0
        def level(mask):
            if mask not in local:
                selected = [e for i,e in enumerate(edges) if mask>>i&1]
                incidence = persistence._rank((1<<i)|(1<<j) for i,j in selected)
                boundaries = [b for b in triangle_masks if b&mask==b]
                local[mask] = (n-incidence,len(selected)-incidence,boundaries,persistence._rank(boundaries))
            return local[mask]
        for j,t in enumerate(levels):
            for s in levels[:j+1]:
                a,b = masks[s],masks[t]
                key = (a,b)
                if key in previous:
                    expected = previous[key]
                    reused += 1
                else:
                    _,cycles,_,_ = level(a)
                    components,_,boundary,rank = level(b)
                    expected = (components,cycles-rank+persistence._rank(c&~a for c in boundary))
                observed = tuple(sum(r['birth']<=s and (r['death'] is None or t<r['death']) for r in rows) for rows in bars)
                if expected != observed:
                    raise ValueError('Streaming persistent rank mismatch')
                ranks[key] = expected
        report = {'schema':'tga-persistence/1','matrix_sha256':fingerprint(matrix),
                  'vertices':n,'simplices':len(order),'levels':levels,'h0':bars[0],'h1':bars[1],
                  'zero_length_pairs':{'h0':zero[0],'h1':zero[1]},
                  'rank_oracle':{'status':'PASS','level_pairs_checked':len(ranks)},
                  'scope':'Finite integer-weight flag filtration, F2; no causal or semantic inference',
                  'execution_authorized':False,'scientific_validity_established':False}
        result = {'report':report,'sha256':fingerprint(report)}
        # Commit cache only after every rank comparison succeeds. No caller-owned
        # mutable report, matrix, or externally serialized cache is retained.
        self._n,self._order,self._columns,self._ranks = n,order,tuple(columns),ranks
        return {'result':result,'reused_columns':prefix,'recomputed_columns':len(order)-prefix,
                'reused_rank_pairs':reused,'recomputed_rank_pairs':len(ranks)-reused}


def analyze(request):
    io.keys(request,'matrices verify_exact')
    frames,verify = request['matrices'],request['verify_exact']
    if not isinstance(frames,list) or not 1<=len(frames)<=MAX_FRAMES or type(verify) is not bool:
        raise ValueError('Invalid bounded stream')
    stream = Stream()
    outputs = []
    for matrix in frames:
        row = stream.update(matrix)
        if verify and not strict_equal(row['result'],persistence.analyze(matrix)):
            raise ValueError('Exact engine disagreement')
        outputs.append(row)
    report = {'schema':'tga-stream/1','request_sha256':fingerprint(request),'frames':outputs,
              'exact_crosscheck':'PASS' if verify else 'NOT_RUN',
              'scope':'Ordered complete snapshots, positional vertex identity; in-memory previous-frame cache only',
              'execution_authorized':False,'release_disposition':'HOLD'}
    return {'report':report,'sha256':fingerprint(report)}


def replay(request,submitted):
    if not strict_equal(submitted,analyze(request)):
        raise ValueError('Streaming report mismatch')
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
        p.exit(1,'STREAM_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
