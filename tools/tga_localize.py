"""Bounded H1 localization and hypothetical edge-addition repair planning."""
import argparse
from itertools import combinations
import json
from pathlib import Path

from tga_core import fingerprint, persistence, strict_equal
from tools import tga_prospective as io, tga_zigzag as z


def analyze(request):
    io.keys(request,'vertices matrix threshold candidates budget used reserve')
    vertices,matrix,t = (request[k] for k in ('vertices','matrix','threshold'))
    if not isinstance(vertices,list) or not 1<=len(vertices)<=8 or any(not io.ident(v) for v in vertices) or len(set(vertices))!=len(vertices):
        raise ValueError('Expected fixed unique vertex identifiers')
    n = len(vertices)
    if persistence._validate(matrix)[0]!=n or not io.integer(t,0,1000):
        raise ValueError('Invalid graph or threshold')
    if any(not io.integer(request[k],0,10**9) for k in ('budget','used','reserve')):
        raise ValueError('Invalid resource units')
    remaining = request['budget']-request['used']-request['reserve']
    if remaining<0:
        raise ValueError('Budget exceeded including reserve')
    edges = list(combinations(range(n),2))
    positions = {e:i for i,e in enumerate(edges)}
    mask = sum(1<<i for i,(a,b) in enumerate(edges) if matrix[a][b]<=t)
    candidates = request['candidates']
    if not isinstance(candidates,list) or len(candidates)>8:
        raise ValueError('Expected at most eight candidates')
    options, seen_edges = {},set()
    for c in candidates:
        io.keys(c,'id edge cost obligation')
        a = c['edge']
        if not io.ident(c['id']) or c['id'] in options or not io.ident(c['obligation']) or not io.integer(c['cost'],1,10**9):
            raise ValueError('Invalid candidate or obligation')
        if not isinstance(a,list) or len(a)!=2 or any(not isinstance(v,str) or v not in vertices for v in a) or a[0]==a[1]:
            raise ValueError('Invalid candidate edge')
        bit = 1<<positions[tuple(sorted(vertices.index(v) for v in a))]
        if bit&mask or bit in seen_edges:
            raise ValueError('Candidate edge already present or duplicated')
        seen_edges.add(bit)
        options[c['id']] = (bit,c['cost'],c['obligation'])
    def chain(bits):
        return [[vertices[a],vertices[b]] for i,(a,b) in enumerate(edges) if bits>>i&1]
    source = z.homology(n,edges,mask,1)
    dim = len(source[0])
    reps = [{'id':f'H{i}','edges':chain(v)} for i,v in enumerate(source[0])]
    plans = []
    for k in range(len(options)+1):
        for ids in combinations(sorted(options),k):
            target_mask = mask | sum(options[i][0] for i in ids)
            target = z.homology(n,edges,target_mask,1)
            image = z.inclusion(source,target)
            image_rank = persistence._rank(image)
            cost = sum(options[i][1] for i in ids)
            plans.append({'candidates':list(ids),'cost':cost,'within_budget':cost<=remaining,
                          'remaining_original_dimension':image_rank,'killed_original_dimension':dim-image_rank,
                          'new_dimension':len(target[0])-image_rank,'target_h1_dimension':len(target[0])})
    feasible = [p for p in plans if p['within_budget'] and p['target_h1_dimension']==0]
    best_cost = min((p['cost'] for p in feasible),default=None)
    best = [p['candidates'] for p in feasible if p['cost']==best_cost]
    certificate = None
    if best:
        ids = best[0]
        target_mask = mask | sum(options[i][0] for i in ids)
        triangles, boundary = [],z.Basis()
        for tri in combinations(range(n),3):
            bits = sum(1<<positions[e] for e in combinations(tri,2))
            if bits&target_mask==bits:
                boundary.add(bits,1<<len(triangles))
                triangles.append(tri)
        fills = []
        for i,v in enumerate(source[0]):
            remainder,label = boundary.reduce(v)
            if remainder:
                raise ValueError('Optimal repair lacks a filling')
            fills.append({'representative':f'H{i}','triangles':[[vertices[a] for a in tri] for j,tri in enumerate(triangles) if label>>j&1]})
        certificate = {'candidates':ids,'fillings':fills,'declared_obligations':sorted({options[i][2] for i in ids})}
    report = {'schema':'tga-localize/1','request_sha256':fingerprint(request),'threshold':t,
              'baseline_h1_dimension':dim,'representatives':reps,'remaining_budget':remaining,
              'plans':plans,'minimum_cost':best_cost,'minimum_cost_plans':best,'first_optimum_certificate':certificate,
              'status':'REVIEW_CANDIDATES' if best else 'NO_FEASIBLE_ZERO_H1_PLAN',
              'scope':'Fixed-threshold flag H1; basis representatives not canonical or shortest; hypothetical edge additions only',
              'semantic_gaps_validated':False,'obligations_completed':False,'evidence_changed':False,
              'spending_authorized':False,'execution_authorized':False,'release_disposition':'HOLD','human_review_required':True}
    return {'report':report,'sha256':fingerprint(report)}


def replay(request,submitted):
    if not strict_equal(submitted,analyze(request)):
        raise ValueError('Localization report mismatch')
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
        p.exit(1,'LOCALIZE_FAIL: '+str(exc)+'\n')


if __name__=='__main__':
    main()
