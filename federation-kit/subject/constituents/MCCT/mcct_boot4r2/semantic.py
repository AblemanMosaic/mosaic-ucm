"""Native module semantic receiver and independent hosted typed-IR projection.
No native decision is used to construct the expected tape.
"""
import struct
from dataclasses import dataclass
from mcct_boot4 import parser as p, declarations as d
from mcct_general2 import frontend as f, source_oracle as oracle
ROOT=p.ROOT
SOURCE=ROOT/'fixtures/maturity4r2/sem.hlir'
CONFIG={'entry':['sem','main'],'resource_envelope':f.JOURNAL_ENVELOPE,'limits':{'fuel':1000000000,'heap_cells':660000,'allocations':16,'call_depth':128,'loop_limit':65536,'input_max':65536}}
ROW=struct.Struct('<II')
BOUND=p.BOUND

def sources():return d.sources()+[SOURCE.read_bytes()]
def make():
    src=sources();return f.link([f.compile_module(x) for x in src],CONFIG),oracle.check_sources(src,CONFIG)

def code(ty):
    if ty in ('u64','bool','ref'):return {'u64':1,'bool':2,'ref':3}[ty]
    fs=f.fields(ty)
    if not fs:raise ValueError('TYPE_CODE')
    return (1<<(2*len(fs)))+sum(code(t)<<(2*i) for i,t in enumerate(fs))

@dataclass
class Node:
    index:int
    atom:str|None=None
    children:list|None=None

def tree(raw,tape):
    stack=[];top=None
    for i,(off,size,parent,mate,kind,depth) in enumerate(p.TOKEN.iter_unpack(tape[8:]),1):
        if kind==2:stack.pop();continue
        n=Node(i,children=[]) if kind==1 else Node(i,atom=raw[off:off+size].decode('ascii'))
        if stack:stack[-1].children.append(n)
        else:top=n
        if kind==1:stack.append(n)
    return top

def reference(raw):
    """Reconstruct syntax independently of native components, align hosted typed IR
    to source nodes, and independently reconstruct lexical and call targets.
    Exact result is an acceptance decision plus typed tape, not a canonical object.
    """
    t=p.reference(raw)
    if t['status']!='COMPUTED':return t
    try:obj=f.compile_module(raw)
    except f.SourceError:return p.REFUSED.copy()
    tape=bytes.fromhex(t['output_hex']);top=tree(raw,tape);count=int.from_bytes(tape[:8],'little');rows=[(0,0)]*count
    _,mod,eff,imports,exports,*funcs=top.children
    calls={(mod.atom,n.children[1].atom):n.children[1].index for n in funcs}
    calls.update({(n.children[1].atom,n.children[2].atom):n.children[2].index for n in imports.children[1:]})
    def visit(n,v,env):
        op=v['op'];target=0
        if op=='var':target=env[v['name']]
        if op=='call':target=calls[v['module'],v['function']]
        rows[n.index-1]=(code(v['type']),target)
        if n.atom is not None:return
        a=n.children[1:]
        if op=='const':return
        if op=='let':
            visit(a[1],v['value'],env);visit(a[2],v['body'],{**env,a[0].atom:a[0].index});return
        if op=='if':
            for x,k in zip(a,('condition','yes','no')):visit(x,v[k],env)
            return
        if op=='require':visit(a[0],v['condition'],env);visit(a[1],v['body'],env);return
        if op=='fold':
            visit(a[2],v['count'],env);visit(a[3],v['initial'],env);visit(a[4],v['body'],{**env,a[0].atom:a[0].index,a[1].atom:a[1].index});return
        if op=='while':
            visit(a[1],v['initial'],env);scope={**env,a[0].atom:a[0].index};visit(a[2],v['condition'],scope);visit(a[3],v['body'],scope);return
        args=a[2:] if op=='call' else a[1:] if op in ('record','field') else a
        if len(args)!=len(v['args']):raise ValueError('PROJECTION_ARITY')
        for x,y in zip(args,v['args']):visit(x,y,env)
    for n in funcs:
        _,name,params,ret,body=n.children;env={x.children[0].atom:x.children[0].index for x in params.children[1:]};visit(body.children[1],obj['functions'][name.atom]['body'],env)
    return {'status':'COMPUTED','output_hex':(struct.pack('<Q',count)+b''.join(ROW.pack(*r) for r in rows)).hex()}

def oracle_accept(raw):
    """Source oracle normally checks a whole linked image. Give it declared
    import signatures as non-executed synthetic stubs and an independent entry.
    A module-local judgment is only comparable if stubs can form a linked image.
    No imported bodies or original application are executed by this witness.
    """
    try:top=oracle.read_module(raw)
    except oracle.Rejected:return False
    if not isinstance(top,list) or len(top)<6 or top[0]!='module':return False
    # Malformed declaration shapes can be rejected by oracle; use empty donor set
    # unless the import header is structurally interpretable.
    from collections import defaultdict
    donors=defaultdict(list);effs={};comparable=True
    def body(t):
        if t=='u64':return '(u64 0)'
        if t=='bool':return 'false'
        if t=='ref':return '(alloc (u64 0))'
        if isinstance(t,str) and t.startswith('rec_') and 1<=len(t[4:])<=8 and set(t[4:])<=set('ubr'):
            return '(record '+t+' '+' '.join(body({'u':'u64','b':'bool','r':'ref'}[c]) for c in t[4:])+')'
        raise ValueError('BAD_TYPE')
    try:
        for a in top[3][1:]:
            _,m,n,params,ret,e=a
            if a[0]!='import' or params[0]!='params' or ret[0]!='returns' or e[0]!='effects' or len(ret)!=2 or len(e)!=2:raise ValueError('SHAPE')
            if m==top[1]:continue
            if m in effs and effs[m]!=e[1]:comparable=False
            effs[m]=e[1]
            if len(params)>17:comparable=False
            # Keep duplicates in the original subject, but no duplicate donor fn.
            if any(k==n for k,_ in donors[m]):continue
            args=' '.join('(p%d %s)'%(i,t) for i,t in enumerate(params[1:]))
            donors[m].append((n,f'(fn {n} (params {args}) (returns {ret[1]}) (body {body(ret[1])}))'))
    except (TypeError,IndexError,ValueError,KeyError):donors.clear()
    if not comparable or len(donors)>30:return None
    stub='witness_entry'
    while stub in donors or stub==top[1]:stub+='x'
    src=[raw]
    for m,rows in donors.items():src.append((f'(module {m} (effects {effs[m]}) (imports) (exports '+ ' '.join(n for n,_ in rows)+') '+' '.join(v for _,v in rows)+')').encode('ascii'))
    src.append(f'(module {stub} (effects none) (imports) (exports main) (fn main (params) (returns u64) (body (u64 0))))'.encode())
    cfg={'entry':[stub,'main'],'limits':{'fuel':1,'heap_cells':0,'allocations':0,'call_depth':1,'loop_limit':0,'input_max':0}}
    try:oracle.check_sources(src,cfg);return True
    except oracle.Rejected:return False

def sample(expr,ret='u64',params='',eff='none',imports='',exports='main',more='',name='a'):
    return f'(module {name} (effects {eff}) (imports {imports}) (exports {exports}) (fn main (params {params}) (returns {ret}) (body {expr})) {more})'.encode()

def roster():
    cases=[('basic',sample('(add (u64 2) (u64 3))')),('scope',sample('(let x (u64 2) (let y (add x (u64 3)) (add x y)))')),('sibling_scope',sample('(add (let x (u64 1) x) (let x (u64 2) x))')),('recursive',sample('(call a f (u64 4))',more='(fn f (params (n u64)) (returns u64) (body (if (eq n (u64 0)) n (call a f (sub n (u64 1))))))')),('record',sample('(field 0 (record rec_ubr (u64 9) false (alloc (u64 1))))')),('record_eight',sample('(field 7 (record rec_uuuuuuuu (u64 0) (u64 1) (u64 2) (u64 3) (u64 4) (u64 5) (u64 6) (u64 7)))')),('while_fold',sample('(let x (fold i a (u64 4) (u64 0) (add i a)) (while j x (lt j (u64 9)) (add j (u64 1))))')),('ref_ops',sample('(let a (alloc (u64 3)) (let w (store a (u64 1) (u64 5)) (add (length a) (load a (u64 1)))))')),('input',sample('(add (input_len) (input_byte (u64 0)))',eff='input')),('import',sample('(call b f (u64 7) true)',eff='input_output',imports='(import b f (params u64 bool) (returns u64) (effects input))')),('max_uint',sample('(u64 18446744073709551615)')),('bools',sample('(if (and (or true false) (not false)) (u64 1) (u64 2))')),('param',sample('(add x x)',params='(x u64)')),('deep_unary',sample('(not '*40+'true'+')'*40,'bool')),('all_numeric',sample('(add (sub (mul (u64 4) (u64 2)) (band (u64 1) (u64 2))) (bxor (bor (shl (u64 1) (u64 2)) (lshr (u64 4) (u64 1))) (u64 0)))'))]
    bad=[('unbound',sample('x')),('wrong_return',sample('true')),('wrong_arithmetic',sample('(add true (u64 0))')),('wrong_arity',sample('(add (u64 0))')),('extra_arity',sample('(add (u64 0) (u64 1) (u64 2))')),('unknown_op',sample('(unknown (u64 0))')),('invalid_identifier',sample('(u64 0)',name='A')),('invalid_type',sample('(u64 0)',ret='i64')),('invalid_effect',sample('(u64 0)',eff='network')),('duplicate_export',sample('(u64 0)',exports='main main')),('missing_export',sample('(u64 0)',exports='other')),('duplicate_function',sample('(u64 0)',more='(fn main (params) (returns u64) (body (u64 1)))')),('duplicate_param',sample('x',params='(x u64) (x u64)')),('reserved_param',sample('(u64 0)',params='(true bool)')),('binding_collision',sample('(let x (u64 1) x)',params='(x u64)')),('reserved_binding',sample('(let false (u64 1) (u64 0))')),('escaped_scope',sample('(add (let x (u64 1) x) x)')),('branch_type',sample('(if true (u64 1) false)')),('fold_type',sample('(fold i a (u64 2) (u64 0) true)')),('fold_collision',sample('(fold i i (u64 2) (u64 0) i)')),('while_condition',sample('(while i (u64 0) i i)')),('record_arity',sample('(field 0 (record rec_ub (u64 0)))')),('record_type',sample('(field 0 (record rec_ub true true))')),('record_eq',sample('(if (eq (record rec_u (u64 0)) (record rec_u (u64 0))) (u64 1) (u64 0))')),('field_range',sample('(field 1 (record rec_u (u64 0)))')),('u64_overflow',sample('(u64 18446744073709551616)')),('leading_zero',sample('(u64 01)')),('negative',sample('(u64 -1)')),('input_effect',sample('(input_len)')),('import_effect',sample('(u64 0)',imports='(import b f (params) (returns u64) (effects input))')),('import_self',sample('(u64 0)',imports='(import a f (params) (returns u64) (effects none))')),('duplicate_import',sample('(u64 0)',imports='(import b f (params) (returns u64) (effects none)) (import b f (params) (returns u64) (effects none))')),('unresolved_local',sample('(call a missing)')),('undeclared_import',sample('(call b missing)')),('call_type',sample('(call b f true)',imports='(import b f (params u64) (returns u64) (effects none))')),('call_arity',sample('(call b f)',imports='(import b f (params u64) (returns u64) (effects none))')),('param_limit',sample('(u64 0)',params=' '.join(f'(x{i} u64)' for i in range(17)))),('malformed',b'(module a'),('empty',b'')]
    out=[{'id':n,'raw':r,'file':None,'interpret':True} for n,r in cases+bad]
    for q in sorted((ROOT/'fixtures').glob('maturity3*/*.hlir'))+sorted(p.SOURCE.parent.glob('*.hlir'))+[SOURCE]:
        rel=q.relative_to(ROOT).as_posix();out.append({'id':rel,'raw':q.read_bytes(),'file':rel,'interpret':True})
    return out


def resource_case():
    return {'id':'nested_calls_resource_boundary','raw':sample('(call a f '*42+'(u64 1)'+')'*42,more='(fn f (params (x u64)) (returns u64) (body x))'),'file':None,'interpret':True}

def receive(raw,tape):
    """Hosted bridge into the *existing* local checked-object format.
    This is a validating receiver, not native typed-object generation.
    """
    expected=reference(raw)
    if expected['status']!='COMPUTED' or type(tape) is not bytes or tape.hex()!=expected['output_hex']:
        raise ValueError('SEMANTIC_TAPE_CORRESPONDENCE')
    obj=f.compile_module(raw)
    return obj
