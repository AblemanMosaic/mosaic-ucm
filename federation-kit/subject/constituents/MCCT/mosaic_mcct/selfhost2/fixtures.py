"""Frozen compiler qualification corpus; expectations do not use either emitter."""
import struct,random
from mcct_common import ROOT
from ..selfhost.campaign import inputs as inherited_inputs,NAMES

COMPILER=ROOT/'fixtures/selfhost2/native_compiler.hlir'

def arith_source(t,op):
    width={'u8':8,'u32':32,'u64':64}[t]
    dst={'u8':'u32','u32':'u64','u64':'u8'}[t]
    boolean=op in ('eq','lt','not','and','or')
    ret='bool' if boolean else dst if op=='cast' else t
    e=f'({op} x y)'
    if op=='bnot':e='(bnot x)'
    if op=='cast':e=f'(cast {dst} x)'
    if op=='not':e=f'(not (eq x ({t} 0)))'
    if op in ('and','or'):e=f'({op} (not (eq x ({t} 0))) (not (eq y ({t} 0))))'
    publish='(if v (block (put output byte (u64 0) (u8 1))) (block (put output byte (u64 0) (u8 0)))) (return (u64 1))' if boolean else '''(assign i (u64 0))
      (while 8 (lt i (u64 8)) (block
        (put output byte i (cast u8 (lshr (cast u64 v) (mul i (u64 8)))))
        (assign i (add i (u64 1))))) (return (u64 8))'''
    return f'''(module sample_{t}_{op}
 (entry main) (fuel 30000) (effects bounded_stream) (input 16) (output 8)
 (fn main (params) (locals (i u64) (a u64) (b u64) (x {t}) (y {t}) (v {ret})) (returns u64)
   (block (require (eq (len input) (u64 16)))
      (while 8 (lt i (u64 8)) (block
        (assign a (bor a (shl (cast u64 (get input byte i)) (mul i (u64 8)))))
        (assign b (bor b (shl (cast u64 (get input byte (add i (u64 8)))) (mul i (u64 8)))))
        (assign i (add i (u64 1)))))
      (assign x (cast {t} a)) (assign y (cast {t} b))
      (assign v {e}) {publish})))\n'''.encode('ascii')

def expected_arith(t,op,x,y):
    w={'u8':8,'u32':32,'u64':64}[t];mask=(1<<w)-1;x&=mask;y&=mask
    if op in ('udiv','urem') and y==0:return 6,b''
    if op in ('shl','lshr') and y>=w:return 7,b''
    if op in ('eq','lt','not','and','or'):
        v={'eq':x==y,'lt':x<y,'not':x!=0,'and':bool(x) and bool(y),'or':bool(x) or bool(y)}[op];return 0,bytes([v])
    if op=='cast':v=x&{'u8':0xffffffff,'u32':0xffffffffffffffff,'u64':0xff}[t]
    elif op=='bnot':v=(~x)&mask
    elif op=='add':v=(x+y)&mask
    elif op=='sub':v=(x-y)&mask
    elif op=='mul':v=(x*y)&mask
    elif op=='band':v=x&y
    elif op=='bor':v=x|y
    elif op=='bxor':v=x^y
    elif op=='udiv':v=x//y
    elif op=='urem':v=x%y
    elif op=='shl':v=(x<<y)&mask
    elif op=='lshr':v=x>>y
    else:raise ValueError(op)
    return 0,struct.pack('<Q',v)

def sources():
    for n in NAMES:yield n,(ROOT/'fixtures/selfhost'/f'{n}.hlir').read_bytes(),'inherited'
    for t in ('u8','u32','u64'):
        for op in ('add','sub','mul','udiv','urem','band','bor','bxor','shl','lshr','eq','lt','bnot','cast','not','and','or'):
            yield f'{t}_{op}',arith_source(t,op),'fresh_arithmetic'
    yield 'typed_calls',(ROOT/'fixtures/selfhost2/typed_calls.hlir').read_bytes(),'fresh_composition'
    yield 'nested_loops',(ROOT/'fixtures/selfhost2/nested_loops.hlir').read_bytes(),'fresh_composition'
    yield 'extended',(ROOT/'fixtures/selfhost2/extended.hlir').read_bytes(),'fresh_extended'

def cases():
    yield from inherited_inputs()
    rng=random.Random(7072026)
    for t in ('u8','u32','u64'):
        w={'u8':8,'u32':32,'u64':64}[t];m=(1<<w)-1
        ps=[(0,0),(1,1),(m,1),(0,m),(m,m),(1<<(w-1),1),(m,2),(m,w-1),(m,w),(m,w+1),(1,0),(0xdeadbeef01234567,0x89abcdef76543210)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(4)]
        for op in ('add','sub','mul','udiv','urem','band','bor','bxor','shl','lshr','eq','lt','bnot','cast','not','and','or'):
            n=f'{t}_{op}'
            for i,(x,y) in enumerate(ps):
                st,v=expected_arith(t,op,x,y);yield n,f'fresh:{i}',struct.pack('<QQ',x,y),st,v
            yield n,'short-input',b'\0'*15,10,b''
    for n in range(0,33):
        data=bytes(rng.randrange(256) for _ in range(n))
        # six-argument sum plus conditional zero/typed record access
        exp=bytes(((x+1+2+3+4+5)&255) if x&1 else x^0x55 for x in data)
        yield 'typed_calls',f'length:{n}',data,0,exp
    for n in (0,1,2,4,8,16,32):
        data=bytes(rng.randrange(256) for _ in range(n))
        exp=bytes((x+sum(range(1,4)))&255 for x in data)
        yield 'nested_loops',f'length:{n}',data,0,exp
    for n in (0,1,65536,65537):
        data=b'A'*n;yield 'extended',f'length:{n}',data,0,b'\x01' if n else b'\x00'
    yield 'extended','over-input-limit',b'A'*65538,2,b''

def invalid_sources():
    base=b'(module small (entry main) (fuel 100) (effects bounded_stream) (input 16) (output 16) (fn main (params) (locals (x u64)) (returns u64) (block (assign x (u64 0)) (return x))))'
    mutations=[('missing-paren',base[:-1]),('two-roots',base+b' ()'),('wrong-type',base.replace(b'(assign x (u64 0))',b'(assign x (u8 0))')),('duplicate-local',base.replace(b'(locals (x u64))',b'(locals (x u64) (x u32))')),('unknown-var',base.replace(b'(return x)',b'(return z)')),('unknown-op',base.replace(b'(u64 0)',b'(alien (u64 0))')),('recursion',base.replace(b'(assign x (u64 0))',b'(assign x (call main))')),('write-input',base.replace(b'(assign x (u64 0))',b'(put input byte (u64 0) (u8 0))')),('overflow-u64',base.replace(b'(u64 0)',b'(u64 18446744073709551616)')),('wrong-index-type',base.replace(b'(assign x (u64 0))',b'(assign x (cast u64 (get input byte (u8 0))))')),('wrong-entry-signature',base.replace(b'(params)',b'(params (q u64))')),('missing-return',base.replace(b'(return x)',b'(assign x (u64 1))')),('effects',base.replace(b'bounded_stream',b'ambient')),('old-cap',base.replace(b'(input 16)',b'(input 65537)')),('zero-fuel',base.replace(b'(fuel 100)',b'(fuel 0)')),('bool-cast',base.replace(b'(u64 0)',b'(cast u64 true)')),('forward-call',base.replace(b'(assign x (u64 0))',b'(assign x (call later))')),('bad-name',base.replace(b'(locals (x u64))',b'(locals (add u64))')),('duplicate-field',base.replace(b'(fn main',b'(arena tmp 2 (record (v u64) (v u8))) (fn main')),('duplicate-region',base.replace(b'(fn main',b'(arena tmp 1 (record (v u64))) (arena tmp 1 (record (v u64))) (fn main')),('loop-budget',base.replace(b'(assign x (u64 0))',b'(while 0 true (block))')),('invalid-ascii',base+b'\xff'),('extra-arg',base.replace(b'(u64 0)',b'(u64 0 1)')),('bool-operands',base.replace(b'(u64 0)',b'(add true false)')),('unknown-field',base.replace(b'(u64 0)',b'(cast u64 (get input missing (u64 0)))'))]
    return mutations
