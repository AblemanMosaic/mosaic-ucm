"""Use the frozen CGRE Python implementation and packed native C ABI unchanged."""
import ctypes as C
from pathlib import Path
from .core import validate, independent, observation, need, sha
ARMS=('PYTHON_FULL_BFS','CGRE_PYTHON_SELECTIVE','CGRE_NATIVE_FULL','CGRE_NATIVE_SELECTIVE')
class Edge(C.Structure):_fields_=[('src',C.c_uint32),('dst',C.c_uint32)]
class Report(C.Structure):_fields_=[('affected_count',C.c_uint32),('physical_rows',C.c_uint32),('changed_source_count',C.c_uint32),('affected',C.c_uint64*8)]
class Packed:
    def __init__(self,library,expected_sha256):
        p=Path(library).resolve(strict=True);need(sha(p)==expected_sha256,'BINARY_PIN_MISMATCH');self.library_sha256=expected_sha256
        lib=C.CDLL(str(p));self.lib=lib
        def bind(name,args,result=C.c_int):
            f=getattr(lib,name);f.argtypes=args;f.restype=result
        bind('cgpk_version',[],C.c_uint32);need(lib.cgpk_version()==1,'ABI_VERSION')
        bind('cgpk_create',[C.c_uint32,C.POINTER(Edge),C.c_size_t,C.POINTER(C.c_void_p)])
        bind('cgpk_destroy',[C.c_void_p],None)
        bind('cgpk_patch',[C.c_void_p,C.POINTER(Edge),C.c_size_t,C.c_uint32,C.POINTER(Report)])
        bind('cgpk_read_rows',[C.c_void_p,C.POINTER(C.c_uint64),C.c_size_t])
    def run(self,q,selective):
        validate(q);n=len(q['vertices']);w=(n+63)//64;ctx=C.c_void_p();out=(C.c_uint64*(n*w))();frames=[];physical=[]
        def edges(e):return (Edge*len(e))(*(Edge(a,b) for a,b in e))
        def read():
            need(self.lib.cgpk_read_rows(ctx,out,len(out))==0,'READ_ROWS');rows=[]
            for i in range(n):
                row=[]
                for j in range(w):
                    bits=int(out[i*w+j])
                    while bits:
                        l=bits&-bits;row.append(j*64+l.bit_length()-1);bits-=l
                need(all(x<n for x in row),'NONZERO_PADDING');rows.append(row)
            return rows
        try:
            e=q['revisions'][0];need(self.lib.cgpk_create(n,edges(e),len(e),C.byref(ctx))==0,'CREATE');frames.append({'rows':read(),'affected':[]});physical.append(n)
            for e in q['revisions'][1:]:
                report=Report();need(self.lib.cgpk_patch(ctx,edges(e),len(e),0 if selective else 1,C.byref(report))==0,'PATCH');a=[i for i in range(n) if report.affected[i//64] & (1<<(i%64))];need(len(a)==report.affected_count,'AFFECTED_ROSTER');frames.append({'rows':read(),'affected':a});physical.append(int(report.physical_rows))
        finally:
            if ctx.value:self.lib.cgpk_destroy(ctx)
        return observation(q,frames),physical

def python_selective(q):
    from mosaic_cgre.optimized import Reachability
    validate(q);n=len(q['vertices']);c=Reachability(n,q['revisions'][0]);frames=[{'rows':c.opens(),'affected':[]}];physical=[n]
    for e in q['revisions'][1:]:
        a=c.patch(e);frames.append({'rows':c.opens(),'affected':a});physical.append(len(a))
    return observation(q,frames),physical

def run(q,arm,packed=None):
    need(arm in ARMS,'UNKNOWN_REALIZATION')
    if arm=='PYTHON_FULL_BFS':return independent(q),[len(q['vertices'])]*len(q['revisions'])
    if arm=='CGRE_PYTHON_SELECTIVE':return python_selective(q)
    need(packed is not None,'PINNED_NATIVE_REQUIRED');return packed.run(q,arm=='CGRE_NATIVE_SELECTIVE')
