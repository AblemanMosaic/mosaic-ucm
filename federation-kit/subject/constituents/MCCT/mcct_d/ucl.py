"""Lower HLIR DAG to actual UCL-SH-1 module. I64-only checked primitives.
The adapter is local and unqualified; the compiler and VM are external pinned UCM.
"""
from copy import deepcopy
from .hlir import check_profile
from mcct.model import need
M=2**32; H=2**16
L=lambda x:{'op':'LIT','value':x}
V=lambda x:{'op':'VAR','name':x}
B=lambda name,*args:{'op':'BUILTIN','name':name,'args':list(args)}
C=lambda name,*args:{'op':'CALL','name':name,'args':list(args)}
I=lambda c,t,f:{'op':'IF','condition':c,'then':t,'else':f}
T=lambda name,val,body:{'op':'LET','name':name,'value':val,'body':body}
add=lambda a,b:B('I64_ADD',a,b)
sub=lambda a,b:B('I64_SUB',a,b)
mul=lambda a,b:B('I64_MUL',a,b)
mod=lambda a,b:B('I64_MOD',a,b)
div=lambda a,b:B('I64_DIV',a,b)
lt=lambda a,b:B('I64_LESS',a,b)
eq=lambda a,b:B('EQUAL',a,b)
fn=lambda name,ps,body:{'id':name,'params':[{'id':p,'type':'I64'} for p in ps],'returns':'I64','effect':'NONE','body':body}

def helpers():
    a,b,k,mode=map(V,['a','b','k','mode']);p,q=V('p'),V('q');s=add(p,q)
    bit=I(eq(mode,L(0)),mul(p,q),I(eq(mode,L(1)),I(eq(s,L(0)),L(0),L(1)),mod(s,L(2))))
    bits=I(eq(k,L(0)),L(0),T('p',mod(a,L(2)),T('q',mod(b,L(2)),add(bit,mul(L(2),C('bits',div(a,L(2)),div(b,L(2)),sub(k,L(1)),mode))))))
    shift=I(eq(k,L(0)),a,C('shift',I(eq(mode,L(0)),mod(mul(a,L(2)),L(M)),div(a,L(2))),sub(k,L(1)),mode))
    # Products of two 16-bit limbs < 2^32, sum of cross terms < 2^33;
    # only low 16 bits of the cross sum contribute to low 32 result.
    a0,a1,b0,b1=map(V,['a0','a1','b0','b1'])
    limb=T('a0',mod(a,L(H)),T('a1',div(a,L(H)),T('b0',mod(b,L(H)),T('b1',div(b,L(H)),mod(add(mul(a0,b0),mul(mod(add(mul(a0,b1),mul(a1,b0)),L(H)),L(H))),L(M))))))
    return [fn('bits',['a','b','k','mode'],bits),fn('shift',['a','k','mode'],shift),fn('mul32',['a','b'],limb)]

def function(decl):
    name=decl['computation'];g=decl['graph'];check_profile(name,g)
    def vr(x):return V('v_'+x)
    body=vr(g['output'])
    for n in reversed(g['nodes']):
        op=n['op'];nid='v_'+n['id'];args=[vr(x) for x in n.get('args',[])];a=args[0] if args else None;b=args[1] if len(args)>1 else None
        if op=='input':expr=V('arg_'+n['name'])
        elif op=='const':expr=L(n['value'])
        elif op=='add':expr=mod(add(a,b),L(M))
        elif op=='sub':expr=mod(add(sub(a,b),L(M)),L(M))
        elif op=='mul':expr=C('mul32',a,b)
        elif op in ('and','or','xor'):expr=C('bits',a,b,L(32),L({'and':0,'or':1,'xor':2}[op]))
        elif op=='not':expr=sub(L(M-1),a)
        elif op in ('shl','lshr'):expr=I(lt(b,L(32)),C('shift',a,b,L(int(op=='lshr'))),L(-1))
        elif op in ('udiv','urem'):expr=I(eq(b,L(0)),L(-2),(div if op=='udiv' else mod)(a,b))
        else:raise AssertionError(op)
        if op in ('shl','lshr','udiv','urem'):body=I(lt(V(nid),L(0)),V(nid),body)
        body=T(nid,expr,body)
    for x in reversed(g['inputs']):
        a=V('arg_'+x);body=I(lt(a,L(0)),L(-3),I(lt(a,L(M)),body,L(-3)))
    return fn('fn_'+name,['arg_'+i for i in g['inputs']],body)

def lower(decls,template):
    need(bool(decls) and len(decls)<=64,'MODULE_SIZE')
    names=[d['computation'] for d in decls];need(len(names)==len(set(names)),'MODULE_DUPLICATE_NAME')
    modl=deepcopy(template);modl.update(module_id='mcct.hlir.u32.candidate',entrypoint='fn_'+names[0],functions=helpers()+[function(d) for d in decls],constants=[],imports=[],resources={'max_steps':500000,'max_depth':512,'max_value_bytes':4194304})
    return modl
