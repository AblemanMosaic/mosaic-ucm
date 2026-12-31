"""Representative scalar kernels, with host-orchestrated stream state.
No claim of general memory/effect support. New constant multiplication proposal family.
"""
import hashlib
from mcct.atlas import graph
from mcct.model import root
from mcct_d.hlir import render,parse
from mcct_e.rewrite import expr,sites,replace
from mcct_common import need
MASK=0xffffffff
# x = state (or first operand), y = data (or second operand). No external input files.
SPECS=[
 ('fnv1a','Rolling FNV-1a byte hash',('x','y'),('mul',('xor','x','y'),16777619),2166136261,'byte'),
 ('djb2','DJB2 byte hash',('x','y'),('add',('mul','x',33),'y'),5381,'byte'),
 ('poly31','Polynomial rolling byte hash',('x','y'),('add',('mul','x',31),'y'),0,'byte'),
 ('lcg32','Linear congruential PRNG step',('x',),('add',('mul','x',1664525),1013904223),123456789,'word'),
 ('xorshift32','Xorshift PRNG step',('x',),('xor',('xor',('xor','x',('shl','x',13)),('lshr',('xor','x',('shl','x',13)),17)),('shl',('xor',('xor','x',('shl','x',13)),('lshr',('xor','x',('shl','x',13)),17)),5)),2463534242,'word'),
 ('crc32_bit','Reflected CRC32 bit update',('x','y'),('xor',('lshr',('xor','x','y'),1),('and',('sub',0,('and',('xor','x','y'),1)),0xedb88320)),MASK,'bit'),
 ('adler_sum','Adler-style modular sum update',('x','y'),('urem',('add','x','y'),65521),1,'byte'),
 ('pixel_mix','Packed-channel extraction and scale',('x','y'),('add',('and',('lshr','x',8),255),('mul',('and','y',255),3)),0,'word'),
 ('divrem_mix','Unsigned division/remainder mix',('x','y'),('xor',('udiv','x','y'),('urem','x','y')),123456789,'nonzero'),
 ('dot_product_term','Modular pairwise product term',('x','y'),('mul','x','y'),0,'word')]

def rows():
    return [{'id':n,'description':desc,'initial':s,'data_profile':profile,'declaration':parse(render(n,graph(32,ins,e)).encode())} for n,desc,ins,e,s,profile in SPECS]

def value(seed,idx,tag):return int.from_bytes(hashlib.sha256(f'mcct-k-v1:{seed}:{idx}:{tag}'.encode()).digest()[:4],'little')

def inputs(row,seed,count):
    """Deterministic independent stream payload; x is supplied by caller state."""
    p=row['data_profile'];out=[]
    for i in range(count):
        v=value(seed,i,row['id'])
        out.append(v&255 if p=='byte' else v&1 if p=='bit' else v or 1 if p=='nonzero' else v)
    return out

def signed_digits(k):
    """Nonadjacent form, modulo 2^32. A bounded alternative, not an asserted axiom."""
    k=k if k<2**31 else k-2**32;sign=1 if k>=0 else -1;k=abs(k);i=0;out=[]
    while k:
        if k&1:
            d=2-(k&3);out.append((i,d*sign));k-=d
        i+=1;k>>=1
    return [(i,s) for i,s in out if i<32]

def expansion(e,k):
    terms=signed_digits(k)
    if not 2<=len(terms)<=4:return None
    pos=[('shl',e,i) if i else e for i,s in reversed(terms) if s>0];neg=[('shl',e,i) if i else e for i,s in reversed(terms) if s<0]
    v=pos.pop(0) if pos else 0
    for a in pos:v=('add',v,a)
    for a in neg:v=('sub',v,a)
    return v

def new_proposals(g):
    e=expr(g)
    def walk(x,path=()):
        if isinstance(x,tuple):
            if x[0]=='mul' and type(x[2]) is int:
                a=expansion(x[1],x[2]);
                if a is not None:yield path,a
            for i,c in enumerate(x[1:],1):yield from walk(c,path+(i,))
    out=[]
    for path,a in walk(e):
        h=graph(32,g['inputs'],replace(e,path,a))
        if len(h['nodes'])<=24 and root(h)!=root(g):out.append({'rule':'signed_digit_constant_multiply','site':list(path),'graph':h})
    return out
