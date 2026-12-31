"""Independent semantic checker for positive R1 claims; no precision/realize imports.
Local hash consistency is not authenticity. HELD and DIAGNOSTIC_ONLY assert no numerical fact.
"""
from fractions import Fraction as Q
import hashlib,json,math

class CheckError(ValueError): pass

def check(p,msg):
    if not p: raise CheckError(msg)
def h(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
EXPECTED_POLICY={'version':'CRC-R1-C1','max_nodes':96,'max_coefficient_bits':12000,'max_precision':128,'strategies':['field','interval','binary64','physical'],'physical':'NOT_ESTABLISHED'}

def rational(s):
    check(type(s) is str,'rational type'); x=Q(s); check(str(x)==s,'rational canonical'); return x

def order(doc):
    check(set(doc)=={'root','nodes'} and isinstance(doc['nodes'],dict) and 0<len(doc['nodes'])<=96,'document'); ns=doc['nodes']; done=set(); active=set(); result=[]
    def walk(k):
        check(k in ns and k not in active,'graph');
        if k in done: return
        active.add(k); n=ns[k]; op=n['op']; literal=op in {'rat','sqrt','exp'}; binary=op in {'add','sub','mul','div'}
        check(literal or binary or op=='pi','operator'); check(set(n)==({'op','args','value'} if literal else {'op','args'}) and type(n['args']) is list and len(n['args'])==(2 if binary else 0) and h(n)==k,'node')
        if literal:
            v=rational(n['value']); check(len(n['value'])<=1000 and (op!='sqrt' or v>=0) and (op!='exp' or abs(v)<=1),'literal')
        for a in n['args']: walk(a)
        active.remove(k); done.add(k); result.append(k)
    walk(doc['root']); check(done==set(ns),'unreachable'); return result

def field_check(doc):
    # Work with 2x2 matrices for multiplication in Q[t]/(t²-2).
    def matrix(a,b): return (a,2*b,b,a)
    def mul(x,y): return tuple(sum(x[2*i+k]*y[2*k+j] for k in range(2)) for i in range(2) for j in range(2))
    vals={}
    for k in order(doc):
        n=doc['nodes'][k]; op=n['op']
        if op=='rat': m=matrix(rational(n['value']),Q(0))
        elif op=='sqrt':
            v=rational(n['value']); m=None
            for d in (1,2):
                u=v/d; r=Q(math.isqrt(u.numerator),math.isqrt(u.denominator))
                if r*r==u: m=matrix(r,0) if d==1 else matrix(0,r); break
            check(m is not None,'not field root')
        elif op=='exp' and rational(n['value'])==0: m=matrix(Q(1),Q(0))
        else:
            check(op in {'add','sub','mul','div'},'not field op'); x,y=(vals[a] for a in n['args'])
            if op=='add': m=tuple(a+b for a,b in zip(x,y))
            elif op=='sub': m=tuple(a-b for a,b in zip(x,y))
            else:
                if op=='div':
                    d=y[0]*y[3]-y[1]*y[2]; check(d!=0,'zero division'); y=tuple(a/d for a in (y[3],-y[1],-y[2],y[0]))
                m=mul(x,y)
        m=tuple(Q(z) for z in m); check(all(max(z.numerator.bit_length(),z.denominator.bit_length())<=12000 for z in (m[0],m[2])),'field bound'); vals[k]=m
    m=vals[doc['root']]; return m[0],m[2]

def pair_sign(a,b):
    if a>=0 and b>=0: return 0 if a==b==0 else 1
    if a<=0 and b<=0: return -1
    if a>0: return 1 if a*a>2*b*b else -1
    return -1 if a*a>2*b*b else 1

def atan_reference(m,n):
    term=Q(1,m); s=Q(0)
    for j in range(n):
        s+=term; term*=-Q(2*j+1,(2*j+3)*m*m)
    return sorted([s,s+term])

def primitive(n,p):
    op=n['op']
    if op=='pi':
        a,b=atan_reference(5,p+3); c,d=atan_reference(239,p+3); return 16*a-4*d,16*b-4*c
    x=rational(n['value'])
    if op=='rat': return x,x
    if op=='exp':
        s=t=Q(1); fac=1
        for j in range(1,p+4):
            t=t*x/j; s+=t; fac*=j
        err=Q(2,fac*(p+4)); return s-err,s+err
    raise CheckError('primitive')

def enclosure_check(doc,r,request):
    p=r['precision']; w=r['witness']; bits=request['bits']; budget=request['budget']
    check(type(p) is int and bits<=p<=budget and set(w)==set(doc['nodes']),'witness domain'); vals={}
    for k in order(doc):
        n=doc['nodes'][k]; op=n['op']; check(type(w[k]) is list and len(w[k])==2,'interval'); l,u=map(rational,w[k]); check(l<=u and all(max(z.numerator.bit_length(),z.denominator.bit_length())<=12000 for z in (l,u)),'interval bounds')
        if op=='sqrt':
            x=rational(n['value']); check(0<=l and l*l<=x<=u*u,'sqrt witness')
        elif op in {'rat','pi','exp'}:
            a,b=primitive(n,p); check(l<=a<=b<=u,'primitive witness')
        else:
            (a,b),(c,d)=(vals[x] for x in n['args'])
            if op=='add': z=[a+c,b+d]
            elif op=='sub': z=[a-d,b-c]
            elif op=='mul': z=[x*y for x in (a,b) for y in (c,d)]
            else:
                check(c>0 or d<0,'division interval crosses zero'); z=[x/y for x in (a,b) for y in (c,d)]
            check(l<=min(z) and max(z)<=u,'composite witness')
        vals[k]=(l,u)
    lo,hi=vals[doc['root']]
    if request['kind']=='enclose': check(hi-lo<=Q(1,2**bits),'width')
    else: check((lo>0 and r['sign']==1) or (hi<0 and r['sign']==-1) or (lo==hi==0 and r['sign']==0),'sign witness')

def verify(doc,receipt,policy_pin,doc_pin=None,request_pin=None):
    order(doc); check(set(receipt)=={'policy','document','request','result','receipt'},'receipt schema'); body={k:v for k,v in receipt.items() if k!='receipt'}
    check(h(body)==receipt['receipt'] and receipt['policy']==policy_pin==h(EXPECTED_POLICY) and receipt['document']==h(doc),'pins'); check(doc_pin is None or doc_pin==h(doc),'document pin')
    q=receipt['request']; check(request_pin is None or request_pin==h(q),'request pin'); check(set(q)=={'kind','strategy','bits','budget'},'request schema'); k,s,b,p=(q[x] for x in ('kind','strategy','bits','budget'))
    check(k in ('exact','enclose','sign','diagnostic','physical') and s in EXPECTED_POLICY['strategies'] and type(b) is type(p) is int and 1<=b<=p<=128,'request domain'); r=receipt['result']; standing=r['standing']
    if standing=='EXACT':
        check(s=='field' and k in ('exact','sign') and set(r)==({'standing','pair','sign'} if k=='sign' else {'standing','pair'}),'exact authority')
        check(type(r['pair']) is list and len(r['pair'])==2,'pair schema'); a,b=map(rational,r['pair']); check((a,b)==field_check(doc),'exact value'); check(all(max(z.numerator.bit_length(),z.denominator.bit_length())<=12000 for z in (a,b)),'pair bound')
        if k=='sign': check(type(r['sign']) is int and r['sign']==pair_sign(a,b),'exact sign')
    elif standing=='ENCLOSURE':
        check(s=='interval' and k in ('enclose','sign') and set(r)==({'standing','precision','witness','sign'} if k=='sign' else {'standing','precision','witness'}),'interval authority')
        if k=='sign': check(type(r['sign']) is int,'sign type')
        enclosure_check(doc,r,q)
    elif standing=='HELD':
        check(set(r)=={'standing','reason'} and r['reason'] in ('STRATEGY_NOT_AUTHORIZED_FOR_CLAIM','OUTSIDE_FIELD','DIVISION_BY_ZERO','DENOMINATOR_UNRESOLVED','RESOURCE_LIMIT','PRECISION_BUDGET','FLOAT_FAILURE','NO_PHYSICAL_EVIDENCE'),'hold shape')
    elif standing=='DIAGNOSTIC_ONLY':
        check(s=='binary64' and k=='diagnostic' and set(r)=={'standing','hex'} and math.isfinite(float.fromhex(r['hex'])),'diagnostic shape')
    else: raise CheckError('unknown standing')
    return standing
