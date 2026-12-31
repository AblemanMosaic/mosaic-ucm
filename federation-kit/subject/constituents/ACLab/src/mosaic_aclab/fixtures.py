"""Deterministic synthetic graph fixtures. Labels carry scoped identity, not inferred meaning."""
from .core import SCHEMA,validate

def make(domain,mode,variant=0,n=96,updates=6):
    # Source: separate synthetic CFG regions with backedges and cross-region flow.
    # Target: distinct fanout/fanin dependencies organized around hub layers.
    edges=set()
    if domain=='compiler-cfg':
        for i in range(n):
            if i%12<11 and i+1<n:edges.add((i,i+1))
            if i%12==3 and i+3<n:edges.add((i,i+3))
            if i%12==8:edges.add((i,i-5))
            if variant and i%24==11 and i+1<n:edges.add((i,i+1))
    else:
        for i in range(n):
            b=(i//16)*16
            if i%16 and i%16<=7:edges.add((b,i))
            elif i%16>=8:
                edges.add((b+1+(i%7),i))
                if i%3==0:edges.add((b+2,i))
            if variant and i%32==0 and i+16<n:edges.add((i,i+16))
    initial=set(edges);revisions=[]
    def capture(e):return [list(x) for x in sorted(e)]
    revisions.append(capture(edges))
    for k in range(updates):
        edges=set(initial)
        if mode=='local':
            a=(k*13+variant*3+10)%n;b=(a+5+k)%n
            if (a,b) in edges:edges.remove((a,b))
            else:edges.add((a,b))
        else:
            for a in range(n):
                b=(a+17+k+variant)%n
                if (a,b) in edges:edges.remove((a,b))
                else:edges.add((a,b))
        revisions.append(capture(edges))
    prefix='block' if domain=='compiler-cfg' else 'component'
    return validate({'schema':SCHEMA,'id':f'{prefix}-{mode}-{variant}-{n}-{updates}','domain':domain,'vertices':[f'{prefix}.{i:03}' for i in range(n)],'revisions':revisions,'scope':'EXACT_DECLARED_FINITE_GRAPH'})

def training():return [make('compiler-cfg',mode,v) for mode in ('local','broad') for v in (0,1)]
def transfer():return [make('system-dependencies',mode,v) for mode in ('local','broad') for v in (0,1)]+[make('system-dependencies','local',0,32,2)]
