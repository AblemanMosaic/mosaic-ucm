"""R005 portable plan transport. Source selection and instruction selection stay hosted.
The plan is not a general foreign-object trust/admission format.
"""
import struct
from pathlib import Path
from mcct_general2 import frontend as f, source_oracle as oracle
from mcct_portable5 import emit
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'fixtures/maturity5r5/pelf.hlir'
MAGIC=b'MCCTPF01'; MAX_INPUT=524288
CONFIG={'entry':['pelf','main'],'resource_envelope':f.JOURNAL_ENVELOPE,'limits':dict(fuel=100_000_000,heap_cells=600_000,allocations=4,call_depth=16,loop_limit=524288,input_max=MAX_INPUT)}
REFUSED={'status':'REFUSED','reason':'REQUIRE'}

def make():
    src=SOURCE.read_bytes();return f.link([f.compile_module(src)],CONFIG),oracle.check_sources([src],CONFIG)

def packet(machine,words,relocations,data):
    raw=MAGIC+struct.pack('<4I',machine,len(words),len(relocations),data)+struct.pack('<'+'I'*len(words),*words)+b''.join(struct.pack('<II',*r) for r in relocations)
    if len(raw)>MAX_INPUT:raise ValueError('PLAN_INPUT_ENVELOPE')
    return raw

def lower(image,target):
    machine,meta=emit.lower_plan(image,target)
    relocs=sorted((i,machine.labels[n]//4) for i,k,n in machine.fix)
    # No semantic transformation in transport: preserve original words and exact target word positions.
    return packet(emit.TARGETS[target][1],machine.words,relocs,meta['data_bytes'])

def reference(raw):
    """Independent packet decoder and relocation equations using signed Python arithmetic."""
    if len(raw)>MAX_INPUT:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
    if len(raw)<24 or raw[:8]!=MAGIC:return REFUSED.copy()
    machine,n,count,data=struct.unpack_from('<4I',raw,8)
    if machine not in (183,243) or not 0<n<=131072 or count>n or not 0<data<67108864 or len(raw)!=24+4*n+8*count:return REFUSED.copy()
    words=list(struct.unpack_from('<'+'I'*n,raw,24));end=0
    for src,dst in struct.iter_unpack('<II',raw[24+4*n:]):
        if not end<=src<n or dst>=n:return REFUSED.copy()
        if machine==183:
            if words[src] not in (0x14000000,0x94000000):return REFUSED.copy()
            words[src]+=((dst-src)%(1<<26));end=src+1
        else:
            if src+1>=n or words[src]!=0xf97 or words[src+1] not in (0xf8067,0xf80e7):return REFUSED.copy()
            hi,lo=divmod((dst-src)*4+2048,4096);lo-=2048
            words[src]+=((hi% (1<<20))<<12);words[src+1]+=((lo%4096)<<20);end=src+2
    code=struct.pack('<'+'I'*n,*words)
    # Independently serialize the fixed ELF64 record layout, not the inherited elf() helper.
    header=bytearray(65536)
    def put(off,n,v):header[off:off+n]=v.to_bytes(n,'little')
    header[:7]=b'\x7fELF\x02\x01\x01'
    for off,n,v in [(16,2,2),(18,2,machine),(20,4,1),(24,8,0x410000),(32,8,64),(52,2,64),(54,2,56),(56,2,3)]:put(off,n,v)
    size=len(header)+len(code)
    for i,row in enumerate(((1,5,0,0x400000,0x400000,size,size,65536),(1,6,0,0x4000000,0x4000000,0,data,65536),(0x6474e551,6,0,0,0,0,0,16))):
        off=64+56*i
        for n,v in zip((4,4,8,8,8,8,8,8),row):put(off,n,v);off+=n
    return {'status':'COMPUTED','output_hex':(bytes(header)+code).hex()}

def controls():
    # Ordinary wire-format and displacement boundary controls. These packets are data,
    # never executed as generated programs. Fixed before qualification.
    a=0x14000000; bl=0x94000000; rv=0xf97; j=0xf8067; c=0xf80e7
    nop=0xd503201f; rvnop=0x13
    simple=packet(183,[a,nop,bl],[(0,2),(2,0)],4096)
    v=packet(243,[rv,j,rv,c],[(0,2),(2,0)],4096)
    # RV positive and negative low-12-bit carry boundaries, in words.
    carry=[rv,j]+[rvnop]*510+[rv,c]+[rvnop]*2
    return {'arm-forward-back':simple,'rv-forward-back':v,
            'rv-carry':packet(243,carry,[(0,512),(512,0)],4096),
            'no-relocations':packet(183,[nop],[],4096),
            'empty':b'', 'short':simple[:23], 'bad-magic':b'X'+simple[1:],
            'trailing-byte':simple+b'\0', 'unsupported-machine':packet(62,[a],[],4096),
            'zero-data':packet(183,[a],[],0), 'target-range':packet(183,[a],[(0,1)],4096),
            'wrong-template':packet(183,[nop],[(0,0)],4096),
            'duplicate-source':packet(183,[a,bl],[(0,1),(0,1)],4096),
            'rv-short-pair':packet(243,[rv],[(0,0)],4096),
            'rv-second-word':packet(243,[rv,rvnop],[(0,0)],4096),
            'rv-overlap':packet(243,[rv,j,rv,c],[(0,2),(1,2)],4096),
            'input-limit':bytes(MAX_INPUT+1)}
