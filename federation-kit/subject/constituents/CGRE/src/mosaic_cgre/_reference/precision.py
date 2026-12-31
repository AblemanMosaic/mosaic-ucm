"""R1 bounded exact/constructive numerical profile. All arithmetic claims concern exact input literals."""
from fractions import Fraction as F
from math import isqrt, sqrt, pi, exp, isfinite
from .core import graph, constitution, validate_graph, digest

class Hold(ValueError): pass
MAX_BITS=12000
MAX_NODES=96
ARITY={'rat':0,'sqrt':0,'pi':0,'exp':0,'add':2,'sub':2,'mul':2,'div':2}

def bound(x):
    if max(x.numerator.bit_length(), x.denominator.bit_length())>MAX_BITS: raise Hold('RESOURCE_LIMIT')
    return x

def q(x):
    if type(x) is int: return bound(F(x))
    if type(x) is not str or len(x)>1000: raise ValueError('RATIONAL_LITERAL')
    v=F(x)
    if str(v)!=x: raise ValueError('NONCANONICAL_RATIONAL')
    return bound(v)

class Builder:
    def __init__(self): self.nodes={}
    def node(self,op,*args,value=None):
        n={'op':op,'args':list(args)}
        if value is not None: n['value']=str(q(value))
        key=digest(n); self.nodes[key]=n; return key
    def rat(self,x): return self.node('rat',value=x)
    def root(self,r): return self.node('sqrt',value=r)
    def exp(self,r): return self.node('exp',value=r)
    def pi(self): return self.node('pi')
    def op(self,op,a,b): return self.node(op,a,b)
    def document(self,root):
        seen={}
        def visit(k):
            if k in seen: return
            n=self.nodes[k]
            for a in n['args']: visit(a)
            seen[k]=n
        visit(root); return {'root':root,'nodes':seen}

def validate(doc):
    if not isinstance(doc,dict) or set(doc)!={'root','nodes'} or not isinstance(doc['nodes'],dict): raise ValueError('DOC_SCHEMA')
    ns=doc['nodes']; root=doc['root']
    if not 0<len(ns)<=MAX_NODES: raise ValueError('NODE_LIMIT')
    seen=set(); active=set(); order=[]
    def visit(k):
        if k in seen: return
        if k in active or k not in ns: raise ValueError('INVALID_DAG')
        active.add(k); n=ns[k]
        if not isinstance(n,dict): raise ValueError('NODE_SCHEMA')
        op=n.get('op'); has=op in ('rat','sqrt','exp')
        if op not in ARITY or set(n)!=({'op','args','value'} if has else {'op','args'}) or not isinstance(n['args'],list) or len(n['args'])!=ARITY[op] or digest(n)!=k: raise ValueError('NODE_SCHEMA')
        if has:
            v=q(n['value'])
            if type(n['value']) is not str or (op=='sqrt' and v<0) or (op=='exp' and abs(v)>1): raise ValueError('LITERAL_DOMAIN')
        for a in n['args']: visit(a)
        active.remove(k); seen.add(k); order.append(k)
    visit(root)
    if seen!=set(ns): raise ValueError('UNREACHABLE_NODE')
    return order

def relational(doc):
    """Lossless R0 graph projection. Signature specialized to document literals, not a general R0 rewrite program."""
    validate(doc); ns=doc['nodes']; nodes={'@root':'expression-root'}; edges=[('@root','value',doc['root'])]
    for k,n in ns.items():
        nodes[k]=n['op']+(':'+n['value'] if 'value' in n else '')
        edges.extend((k,'arg'+str(i),a) for i,a in enumerate(n['args']))
    types=set(nodes.values()); literals=types-{'expression-root'}; ops={x for x in literals if x in ('add','sub','mul','div')}
    rel={'value':[('expression-root',x) for x in literals]}
    rel.update({r:[(a,b) for a in ops for b in literals] for r in ('arg0','arg1')})
    c=constitution(types,rel,{})
    g=graph(nodes,edges); validate_graph(g,c); return g,c

def from_relational(g,c):
    validate_graph(g,c); roots=[k for k,t in g['nodes'].items() if t=='expression-root']
    if len(roots)!=1: raise ValueError('ROOT')
    rt=roots[0]; idx={}
    for a,r,b in g['edges']:
        if (a,r) in idx: raise ValueError('MULTIPLE_ARGUMENTS')
        idx[a,r]=b
    if (rt,'value') not in idx: raise ValueError('ROOT')
    bu=Builder(); active=set(); memo={}; used={(rt,'value')}
    def decode(k):
        if k in memo: return memo[k]
        if k in active or k==rt: raise ValueError('GRAPH_CYCLE')
        active.add(k); t=g['nodes'][k]; op,sep,value=t.partition(':')
        if op not in ARITY or bool(sep)!=(op in ('rat','sqrt','exp')): raise ValueError('GRAPH_TYPE')
        args=[]
        for i in range(ARITY[op]):
            e=(k,'arg'+str(i)); used.add(e); args.append(decode(idx[e]))
        m=bu.node(op,*args,value=value if sep else None); memo[k]=m; active.remove(k); return m
    root=decode(idx[rt,'value'])
    if set(memo)|{rt}!=set(g['nodes']) or used!=set(idx): raise ValueError('GRAPH_EXTRA')
    doc=bu.document(root); validate(doc); return doc

def rational_sqrt(v):
    a,b=isqrt(v.numerator),isqrt(v.denominator)
    return F(a,b) if a*a==v.numerator and b*b==v.denominator else None

def field(doc):
    """Q(sqrt(2)), unique normal form (a,b); not a general algebraic-number field."""
    vals={}
    for k in validate(doc):
        n=doc['nodes'][k]; op=n['op']
        if op=='rat': z=(q(n['value']),F(0))
        elif op=='sqrt':
            v=q(n['value']); r=rational_sqrt(v)
            if r is not None: z=(r,F(0))
            else:
                r=rational_sqrt(v/2)
                if r is None: raise Hold('OUTSIDE_FIELD')
                z=(F(0),r)
        elif op=='exp' and q(n['value'])==0: z=(F(1),F(0))
        elif op in ('pi','exp'): raise Hold('OUTSIDE_FIELD')
        else:
            a,b=vals[n['args'][0]]; c,d=vals[n['args'][1]]
            if op=='add': z=(a+c,b+d)
            elif op=='sub': z=(a-c,b-d)
            elif op=='mul': z=(a*c+2*b*d,a*d+b*c)
            else:
                norm=c*c-2*d*d
                if not norm: raise Hold('DIVISION_BY_ZERO')
                z=((a*c-2*b*d)/norm,(b*c-a*d)/norm)
        vals[k]=tuple(map(bound,z))
    return vals[doc['root']]

def sign_pair(z):
    a,b=z
    sg=lambda x:(x>0)-(x<0)
    if a==0: return sg(b)
    if b==0 or sg(a)==sg(b): return sg(a)
    return sg(a)*sg(a*a-2*b*b)

def root_bounds(v,p):
    scale=1<<p; k=isqrt((v.numerator*scale*scale)//v.denominator)
    lo=F(k,scale)
    return (lo,lo if lo*lo==v else F(k+1,scale))

def atan_bounds(m,n):
    s=sum((F((-1)**j,(2*j+1)*m**(2*j+1)) for j in range(n)),F(0))
    t=F((-1)**n,(2*n+1)*m**(2*n+1)); return min(s,s+t),max(s,s+t)

def pi_bounds(p):
    n=p+3; a,b=atan_bounds(5,n); c,d=atan_bounds(239,n)
    return 16*a-4*d,16*b-4*c

def exp_bounds(v,p):
    # Taylor sum with absolute tail <= 2/(n+1)! for |v|<=1, n>=1.
    from math import factorial
    n=p+3; s=sum((v**j/factorial(j) for j in range(n+1)),F(0)); err=F(2,factorial(n+1)); return s-err,s+err

def intervals(doc,p):
    vals={}
    for k in validate(doc):
        n=doc['nodes'][k]; op=n['op']
        if op=='rat': lo=hi=q(n['value'])
        elif op=='sqrt': lo,hi=root_bounds(q(n['value']),p)
        elif op=='pi': lo,hi=pi_bounds(p)
        elif op=='exp': lo,hi=exp_bounds(q(n['value']),p)
        else:
            a,b=vals[n['args'][0]]; c,d=vals[n['args'][1]]
            if op=='add': lo,hi=a+c,b+d
            elif op=='sub': lo,hi=a-d,b-c
            else:
                if op=='div':
                    if c<=0<=d: raise Hold('DENOMINATOR_UNRESOLVED')
                    c,d=1/d,1/c
                v=(a*c,a*d,b*c,b*d); lo,hi=min(v),max(v)
        vals[k]=(bound(lo),bound(hi))
    return vals

def binary64(doc):
    vals={}
    for k in validate(doc):
        n=doc['nodes'][k]; op=n['op']
        try:
            if op=='rat': z=float(q(n['value']))
            elif op=='sqrt': z=sqrt(float(q(n['value'])))
            elif op=='pi': z=pi
            elif op=='exp': z=exp(float(q(n['value'])))
            else:
                a,b=(vals[i] for i in n['args']); z={'add':lambda:a+b,'sub':lambda:a-b,'mul':lambda:a*b,'div':lambda:a/b}[op]()
        except (OverflowError,ZeroDivisionError): raise Hold('FLOAT_FAILURE')
        if not isfinite(z): raise Hold('FLOAT_FAILURE')
        vals[k]=z
    return vals[doc['root']]
