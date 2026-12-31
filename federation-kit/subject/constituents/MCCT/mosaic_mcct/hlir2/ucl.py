"""Lower checked structured HLIR into actual pinned UCL-SH (pure VM)."""
from copy import deepcopy
from .model import parse,vector,UINT,check_inputs
from mcct_d.ucl import L,V,B,C,I,T,helpers
from mcct.model import need

def get(a,b):return {'op':'GET','value':a,'key':b}
def arr(es):return {'op':'LIST','items':es}
def vt(t):return 'LIST' if vector(t) else 'BOOL' if t=='bool' else 'I64'
def eq(a,b):return B('EQUAL',a,b)
def lt(a,b):return B('I64_LESS',a,b)
def add(a,b):return B('I64_ADD',a,b)
def sub(a,b):return B('I64_SUB',a,b)
def mod(a,b):return B('I64_MOD',a,b)
def not_(a):return B('BOOL_NOT',a)
def fn(n,ps,t,body):return {'id':n,'params':[{'id':k,'type':vt(v)} for k,v in ps],'returns':vt(t),'effect':'NONE','body':body}

def lower(raw,template):
    d=parse(raw);ir=d['ir'];funcs=helpers();serial=0
    def fresh():
        nonlocal serial
        serial+=1;return 'tmp_'+str(serial)
    def guard(cond,code,body):return T(fresh(),B('ASSERT_TRUE',cond,L(code),L(0)),body)
    def check(v,t):
        vec=vector(t)
        if vec:
            et,n=vec
            # IF avoids evaluating GET before shape / length checks.
            checks=L(True)
            for j in reversed(range(n)):checks=I(check(get(v,L(j)),et),checks,L(False))
            return I(B('TYPE_IS',v,L('LIST')),I(eq(B('LIST_LENGTH',v),L(n)),checks,L(False)),L(False))
        if t=='bool':return B('TYPE_IS',v,L('BOOL'))
        return I(B('TYPE_IS',v,L('I64')),I(lt(v,L(0)),L(False),lt(v,L(1<<UINT[t]))),L(False))
    def E(e,env):
        op=e['op'];t=e['type']
        if op=='lit':return L(e['value'])
        if op=='var':return V('v_'+e['name'])
        if op=='let':return T('v_'+e['name'],E(e['value'],env),E(e['body'],{**env,e['name']:e['value']['type']}))
        if op=='if':return I(*(E(a,env) for a in e['args']))
        if op=='fold':
            label='loop_'+fresh();i=e['index'];acc=e['acc'];ps=list(env.items());inner={**env,i:'u32',acc:t};captures=[V('v_'+k) for k in env];idx=V('v_'+i);av=V('v_'+acc)
            body=I(lt(idx,L(e['count'])),C(label,*captures,add(idx,L(1)),E(e['step'],inner)),av)
            funcs.append(fn(label,[('v_'+k,v) for k,v in ps]+[('v_'+i,'u32'),('v_'+acc,t)],t,body))
            return C(label,*captures,L(0),E(e['init'],env))
        es=[E(a,env) for a in e['args']];ids=[fresh() for _ in es];vs=list(map(V,ids));a=vs[0] if vs else None;b=vs[1] if len(vs)>1 else None
        if op=='call':r=C('user_'+e['function'],*vs)
        elif op=='vec':r=arr(vs)
        elif op in ('get','set'):
            n=vector(e['args'][0]['type'])[1];r=get(a,b) if op=='get' else arr([I(eq(b,L(j)),vs[2],get(a,L(j))) for j in range(n)]);r=guard(lt(b,L(n)),'INDEX_RANGE',r)
        elif op=='eq':r=eq(a,b)
        elif op=='lt':r=lt(a,b)
        elif op=='and':r=B('BOOL_AND',a,b)
        elif op=='or':r=I(a,L(True),b)
        elif op=='not':r=not_(a)
        else:
            w=UINT[t];m=L(1<<w)
            if op=='cast':r=mod(a,m)
            elif op=='add':r=mod(add(a,b),m)
            elif op=='sub':r=mod(add(sub(a,b),m),m)
            elif op=='mul':r=mod(C('mul32',a,b),m)
            elif op=='bnot':r=sub(L((1<<w)-1),a)
            elif op in ('band','bor','bxor'):r=C('bits',a,b,L(w),L({'band':0,'bor':1,'bxor':2}[op]))
            elif op in ('shl','lshr'):r=guard(lt(b,L(w)),'SHIFT_RANGE',mod(C('shift',a,b,L(int(op=='lshr'))),m))
            elif op in ('udiv','urem'):r=guard(not_(eq(b,L(0))),'DIVISION_BY_ZERO',B('I64_DIV' if op=='udiv' else 'I64_MOD',a,b))
            else:raise AssertionError(op)
        # Eager left-to-right arguments, including unused arguments and bool operands.
        for k,v in reversed(list(zip(ids,es))):r=T(k,v,r)
        return r
    for f in ir['functions']:
        env={p['name']:p['type'] for p in f['params']};t=f['returns'];r=guard(E(f['ensures'],{**env,'result':t}),'POSTCONDITION_'+f['name'],V('v_result'));r=T('v_result',E(f['body'],env),r);r=guard(E(f['requires'],env),'PRECONDITION_'+f['name'],r)
        for k,v in reversed(list(env.items())):r=guard(check(V('v_'+k),v),'INPUT_TYPE_OR_RANGE',r)
        funcs.append(fn('user_'+f['name'],[('v_'+k,v) for k,v in env.items()],t,r))
    m=deepcopy(template);m.update(module_id='mcct.structured.pure.v1',entrypoint='user_'+ir['entry'],functions=funcs,constants=[],imports=[],resources={'max_steps':2000000,'max_depth':4096,'max_value_bytes':4194304});return m

def compile_bound(raw,ucm_root):
    from pathlib import Path
    from mcct_common import read
    from uclsh.compiler import compile_module_text
    from uclsh.diverse_seed import compile_module_text_diverse
    from uclsh.canonical import canonical_bytes
    m=lower(raw,read(Path(ucm_root)/'fixtures/factorial.ucl.json'));b=canonical_bytes(m);a=compile_module_text(b);c=compile_module_text_diverse(b.decode());need(canonical_bytes(a)==canonical_bytes(c),'UCL_COMPILER_DIVERGENCE');return b,a

def run_bound(raw,values,machine):
    from uclsh.errors import UCLSHRefusal
    d=parse(raw);f=next(f for f in d['ir']['functions'] if f['name']==d['ir']['entry']);check_inputs(f,values)
    try:return {'status':'OK','value':machine.call('user_'+f['name'],[values[p['name']] for p in f['params']])}
    except UCLSHRefusal as e:
        if e.code in ('INDEX_RANGE','DIVISION_BY_ZERO','SHIFT_RANGE') or e.code.startswith(('PRECONDITION_','POSTCONDITION_')):return {'status':'REFUSED','reason':e.code}
        raise
