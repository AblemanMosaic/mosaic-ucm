"""Module declaration index; source structure, not checked semantics or MCIR."""
import struct
from dataclasses import dataclass
from mcct_boot4 import parser as p
from mcct_general2 import frontend as f,source_oracle as oracle
SOURCE=p.SOURCE.parent/'decl.hlir'
CONFIG={**p.CONFIG,'entry':['decl','main'],'resource_envelope':'mcct.general.resources.journal.v1','limits':{**p.CONFIG['limits'],'heap_cells':263000,'allocations':7,'call_depth':32}}
ROW=struct.Struct('<IIII')

def sources():return [p.source(),SOURCE.read_bytes()]
def make():
    src=sources();return f.link([f.compile_module(s) for s in src],CONFIG),oracle.check_sources(src,CONFIG)

@dataclass
class Node:
    i:int
    atom:str|None=None
    children:list|None=None

def reference(raw):
    """Independent syntax-tree declaration traversal, using the regex tape oracle.
    Native indexing skips subtrees via token mates; this implementation walks nodes.
    """
    t=p.reference(raw)
    if t['status']!='COMPUTED':return t
    stack=[];tree=None
    for i,(off,size,parent,mate,kind,depth) in enumerate(p.TOKEN.iter_unpack(bytes.fromhex(t['output_hex'])[8:]),1):
        if kind==2:stack.pop();continue
        node=Node(i,children=[]) if kind==1 else Node(i,atom=raw[off:off+size].decode('ascii'))
        if stack:stack[-1].children.append(node)
        else:tree=node
        if kind==1:stack.append(node)
    def need(ok):
        if not ok:raise ValueError('STRUCTURE')
    def form(n,tag,size=None):
        a=n.children;need(a is not None and len(a)>0 and a[0].atom==tag and (size is None or len(a)==size+1));return a[1:]
    def atom(n):need(n.atom is not None);return n.i
    def single(n,tag):return atom(form(n,tag,1)[0])
    try:
        a=form(tree,'module');need(len(a)>=5);m,ef,im,ex,*fs=a
        rows=[(1,tree.i,atom(m),0),(2,ef.i,single(ef,'effects'),0)]
        ims=form(im,'imports');exs=form(ex,'exports');need(max(len(ims),len(exs),len(fs))<=128)
        for n in ims:
            m,g,params,ret,eff=form(n,'import',5);form(params,'params');single(ret,'returns');single(eff,'effects');rows.append((3,n.i,atom(m),atom(g)))
        for n in exs:rows.append((4,0,atom(n),0))
        for n in fs:
            name,params,ret,body=form(n,'fn',4);form(params,'params');single(ret,'returns');form(body,'body',1);rows.append((5,n.i,atom(name),params.i))
        return {'status':'COMPUTED','output_hex':(struct.pack('<Q',len(rows))+b''.join(ROW.pack(*r) for r in rows)).hex()}
    except ValueError:return p.REFUSED.copy()

def roster():
    base=p.roster()
    basic=b'(module a (effects none) (imports) (exports main) (fn main (params) (returns u64) (body (u64 1))))'
    extras=[('decl_basic',basic),('decl_no_functions',b'(module a (effects none) (imports) (exports))'),('decl_missing_body',basic.replace(b'(body (u64 1))',b'(body)')),('decl_extra_body',basic.replace(b'(body (u64 1))',b'(body 1 2)')),('decl_wrong_header',basic.replace(b'(effects none)',b'(effect none)')),('decl_multi_import',b'(module a (effects input) (imports (import b f (params u64) (returns u64) (effects none)) (import c g (params) (returns u64) (effects input))) (exports main) (fn main (params) (returns u64) (body (u64 1))))'),('decl_structural_not_typing',basic.replace(b'(returns u64)',b'(returns unknown)')),('decl_duplicate_export',basic.replace(b'(exports main)',b'(exports main main)')),('decl_128_functions',b'(module a (effects none) (imports) (exports) '+b' '.join(b'(fn f%d (params) (returns u64) (body (u64 0)))'%i for i in range(128))+b')'),('decl_129_functions',b'(module a (effects none) (imports) (exports) '+b' '.join(b'(fn f%d (params) (returns u64) (body (u64 0)))'%i for i in range(129))+b')')]
    return base+[{'id':n,'raw':r,'file':None,'semantic':True} for n,r in extras]
