"""Local canonical record profile for a bounded, semantic-to-machine lowering slice."""
import struct,itertools
from .encoder import SOURCE, BY_OP, reference
from mcct_common import need
from mcct_g.machine import execute
CHAIN_SOURCE=SOURCE.with_name('chain_compiler.hlir')
NAMES=['addi','add','sub','and','or','xor','mul']
def records():
    for n in range(5):
        for ops in itertools.product(range(1,7),repeat=n):yield [n,*ops,*([0]*(4-n))]
def valid(r):return type(r) is list and len(r)==5 and all(type(v) is int and 0<=v<2**32 for v in r) and 0<=r[0]<=4 and all(1<=x<=6 for x in r[1:1+r[0]]) and all(x==0 for x in r[1+r[0]:])
def values(r):return {'count':r[0],'ops':r[1:]}
def expected_code(r):
    need(valid(r),'CHAIN_RECORD');words=[reference([BY_OP[NAMES[o]]['id'],10,10,11 if o else 0,0]) for o in r[1:]]
    words.extend(reference([BY_OP[o]['id'],10,10,0,32]) for o in ('slli','srli'));words.append(reference([BY_OP['jalr']['id'],0,1,0,0]));return struct.pack('<7I',*words)
def semantic(r,x,y):
    need(valid(r),'CHAIN_RECORD')
    for op in r[1:1+r[0]]:
        x=(x+y if op==1 else x-y if op==2 else x&y if op==3 else x|y if op==4 else x^y if op==5 else x*y)&0xffffffff
    return x
