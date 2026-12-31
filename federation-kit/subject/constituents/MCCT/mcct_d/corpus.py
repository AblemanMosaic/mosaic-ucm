"""Declared deterministic fixture selection; not an exhaustive 32-bit proof."""
import hashlib,itertools
from . import ROOT
from .hlir import parse
from mcct.model import evaluate,root
EDGES=[0,1,2,15,16,31,32,33,65535,65536,0x7fffffff,0x80000000,0xaaaaaaaa,0x55555555,0xffffffff]
PAIR_EDGES=[(v,v) for v in EDGES]+[(0,0xffffffff),(0xffffffff,0),(0xffffffff,1),(0xffffffff,2),(0xffffffff,31),(0xffffffff,32),(0xffffffff,33),(0xffffffff,65535),(0xffffffff,65536),(0x80000000,2),(0xaaaaaaaa,0x55555555),(1,31),(1,32),(1,33),(0x80000000,0xffffffff),(65535,65536),(65536,65536),(1,0)]
def assignments(names,seed):
    if not names:return [{}]
    base=[(n,) for n in EDGES] if len(names)==1 else PAIR_EDGES
    more=[tuple(int.from_bytes(hashlib.sha256(f'mcct-d-v1:{seed}:{i}:{j}'.encode()).digest()[:4],'little') for j in range(len(names))) for i in range(12)]
    return [dict(zip(names,x)) for x in dict.fromkeys(base+more)]
def generate():
    ds=[parse(p.read_bytes()) for p in sorted((ROOT/'fixtures/hlir').glob('*.hlir'))];rows=[]
    for d in ds:
        name=d['computation'];g=d['graph'];seed=name.removesuffix('_original').removesuffix('_alternative');cases=[{'inputs':v,'expected':evaluate(g,v)} for v in assignments(g['inputs'],seed)]
        rows.append({'declaration':d,'function':'mcct_'+name,'cases':cases})
    body={'schema':'mosaic.mcct.d.fixture-corpus.v1','rows':rows,'case_count':sum(len(r['cases']) for r in rows),'defined':sum(c['expected']['status']=='DEFINED' for r in rows for c in r['cases']),'undefined':sum(c['expected']['status']=='UNDEFINED' for r in rows for c in r['cases']),'scope':'selected edges and 12 deterministic hashed assignments per nonconstant computation; exact Batch B dual evaluator; no general equivalence'}
    return {**body,'corpus_root':root(body)}
