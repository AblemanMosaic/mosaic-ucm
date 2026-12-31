"""Independent arithmetic realization: little-endian Boolean digits, ripple operations.
Shares the validated DAG format and undefined outcome vocabulary, not integer operator evaluation.
"""
from .model import Undefined

def digits(x,w):
    out=[]
    for _ in range(w):x,r=divmod(x,2);out.append(bool(r))
    return out

def number(xs):
    v=0
    for x in reversed(xs):v=2*v+int(x)
    return v

def add(a,b,carry=False):
    out=[]
    for p,q in zip(a,b):
        out.append((p!=q)!=carry);carry=(p and q) or (carry and (p!=q))
    return out

def sub(a,b):return add(a,[not p for p in b],True)
def less(a,b):
    for p,q in zip(reversed(a),reversed(b)):
        if p!=q:return not p and q
    return False

def multiply(a,b):
    w=len(a);v=[False]*w
    for i,q in enumerate(b):
        if q:v=add(v,[False]*i+a[:w-i])
    return v

def divide(a,b):
    if not any(b):raise Undefined('DIVISION_BY_ZERO')
    w=len(a);r=[False]*(w+1);d=b+[False];q=[False]*w
    for i in range(w-1,-1,-1):
        r=[a[i]]+r[:-1]
        if not less(r,d):r=sub(r,d);q[i]=True
    return q,r[:w]

def bit_eval(g,values):
    w=g['width'];env={}
    for n in g['nodes']:
        op=n['op'];args=[env[k] for k in n.get('args',[])];a=args[0] if args else [];b=args[1] if len(args)>1 else []
        if op=='input':v=digits(values[n['name']],w)
        elif op=='const':v=digits(n['value'],w)
        elif op=='add':v=add(a,b)
        elif op=='sub':v=sub(a,b)
        elif op=='mul':v=multiply(a,b)
        elif op=='and':v=[p and q for p,q in zip(a,b)]
        elif op=='or':v=[p or q for p,q in zip(a,b)]
        elif op=='xor':v=[p!=q for p,q in zip(a,b)]
        elif op=='not':v=[not p for p in a]
        elif op in ('shl','lshr'):
            k=number(b)
            if k>=w:raise Undefined('SHIFT_RANGE')
            v=[False]*k+a[:w-k] if op=='shl' else a[k:]+[False]*k
        elif op in ('udiv','urem'):
            q,r=divide(a,b);v=q if op=='udiv' else r
        else:raise AssertionError(op)
        env[n['id']]=v
    return number(env[g['output']])
