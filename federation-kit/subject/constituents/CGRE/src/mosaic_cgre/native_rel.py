"""Operator-only native bridge. Never load a library nominated by an agent request.
The supplied digest is a byte pin, not authenticity. Trust the library separately."""
import ctypes as C
from pathlib import Path
import hashlib
from .model import need, Refusal
U=C.c_uint32; N=4096; E=16384; V=128; A=128; L=8192
class Node(C.Structure):_fields_=[('id',U),('type',U)]
class Edge(C.Structure):_fields_=[('src',U),('label',U),('dst',U)]
class Graph(C.Structure):_fields_=[('nn',U),('ne',U),('nodes',Node*N),('edges',Edge*E)]
class Rule(C.Structure):_fields_=[('nv',U),('na',U),('nr',U),('nd',U),('nb',U),('types',U*V),('add_types',U*A),('del_',U*V),('req',Edge*E),('add',Edge*E)]
class Match(C.Structure):_fields_=[('n',U),('ids',U*V)]
class Fresh(C.Structure):_fields_=[('n',U),('ids',U*A)]
class NativeLimit(ValueError):pass
class NativeRewriter:
    def __init__(self,path,expected_sha256):
        path=Path(path).resolve();need(hashlib.sha256(path.read_bytes()).hexdigest()==expected_sha256,'NATIVE_LIBRARY_PIN');self.lib=C.CDLL(str(path));self.lib.cgrk_rel_version.restype=U;need(self.lib.cgrk_rel_version()==1,'NATIVE_ABI_VERSION');self.fn=self.lib.cgrk_rel_rewrite;self.fn.argtypes=[C.POINTER(x) for x in (Graph,Rule,Match,Graph,Fresh)];self.fn.restype=C.c_int32;self.calls=0
    def __call__(self,g,ins,a):
        vs=ins['variables'];alloc=ins['allocate'];need(set(a)=={v for v,t in vs} and len(set(a.values()))==len(a),'MATCH_DOMAIN');need(all(g['nodes'].get(a[v])==t for v,t in vs),'MATCH_TYPE')
        if len(g['nodes'])>N or len(g['edges'])>E or len(vs)>V or len(alloc)>A or len(ins['require_edges'])>E or len(ins['add_edges'])>E:raise NativeLimit('NATIVE_CAPACITY')
        names={};other=0x80000000
        for n in sorted(g['nodes']):
            if n.startswith('n') and n[1:].isascii() and n[1:].isdigit() and len(n)<=5 and int(n[1:])<L and n=='n'+str(int(n[1:])):names[n]=int(n[1:])
            else:names[n]=other;other+=1
        rev={v:k for k,v in names.items()};typ={t:i+1 for i,t in enumerate(sorted(set(g['nodes'].values())|{t for v,t in vs+alloc}))};rtyp={v:k for k,v in typ.items()}
        labs={t:i+1 for i,t in enumerate(sorted({l for _,l,_ in g['edges']+ins['require_edges']+ins['add_edges']}))};rlabs={v:k for k,v in labs.items()}
        vmap={v:i for i,(v,t) in enumerate(vs+alloc)};ig=Graph();ir=Rule();im=Match();og=Graph();fr=Fresh();ig.nn=len(g['nodes']);ig.ne=len(g['edges'])
        for i,(n,t) in enumerate(g['nodes'].items()):ig.nodes[i]=Node(names[n],typ[t])
        for i,(x,l,y) in enumerate(g['edges']):ig.edges[i]=Edge(names[x],labs[l],names[y])
        ir.nv=im.n=len(vs);ir.na=len(alloc);ir.nr=len(ins['require_edges']);ir.nb=len(ins['add_edges']);ir.nd=len(ins['delete'])
        for i,(v,t) in enumerate(vs):ir.types[i]=typ[t];im.ids[i]=names[a[v]]
        for i,(v,t) in enumerate(alloc):ir.add_types[i]=typ[t]
        for i,v in enumerate(ins['delete']):ir.del_[i]=vmap[v]
        for arr,edges in ((ir.req,ins['require_edges']),(ir.add,ins['add_edges'])):
            for i,(x,l,y) in enumerate(edges):arr[i]=Edge(vmap[x],labs[l],vmap[y])
        self.calls+=1;rc=self.fn(C.byref(ig),C.byref(ir),C.byref(im),C.byref(og),C.byref(fr))
        if rc==6:raise NativeLimit('NATIVE_CAPACITY')
        if rc:raise Refusal({1:'NATIVE_INVALID',2:'MATCH_TYPE',3:'MATCH_DOMAIN',4:'MATCH_EDGE',5:'DELETE_DANGLING'}.get(rc,'NATIVE_FAILURE'))
        def name(i):return rev[i] if i in rev else 'n'+str(i)
        return {'nodes':{name(n.id):rtyp[n.type] for n in og.nodes[:og.nn]},'edges':sorted([name(e.src),rlabs[e.label],name(e.dst)] for e in og.edges[:og.ne])},{v:name(fr.ids[i]) for i,(v,t) in enumerate(alloc)}
