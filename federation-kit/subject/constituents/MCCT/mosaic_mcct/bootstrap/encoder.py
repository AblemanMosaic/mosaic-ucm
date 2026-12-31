"""Closed instruction-record transport and independent bit-string reference.
This is an instruction encoder, not a parser, register allocator or general compiler.
"""
import struct
from mcct_common import ROOT, read, need, digest
from ..hlir2.native.lower import compile_hlir2
from ..hlir2.native.machine import decode_all, Machine
from ..hlir2.portable.lower import compile_portable
SOURCE=ROOT/'fixtures/bootstrap/rv64_encoder.hlir'
TARGET='rv64im_zbb_lp64'
LIMIT=2048
RECORD_BYTES=20
OPS=read(ROOT/'spec/bootstrap-opcodes.json')['records']
BY_OP={r['op']:r for r in OPS}
NAMES=['oid','dst','rsa','rsb','imm']
def values(r):return dict(zip(NAMES,r))
def pack(records):
    need(type(records) is list and len(records)<=LIMIT and all(type(r) is list and len(r)==5 and all(type(v) is int and 0<=v<2**32 for v in r) for r in records),'RECORD_TRANSPORT');return b''.join(struct.pack('<5I',*r) for r in records)
def records_for(plan):
    records=[]
    for row in plan:
        r=BY_OP[row['op']];f=r['format'];a=row['args'];d=s=t=k=0
        if f==0:d,s,t=a
        elif f in (1,2):
            d,s,k=a
            if f==1:need(-2048<=k<2048,'SIGNED_I');k%=4096
            else:need(0<=k<64,'SHIFT')
        elif f==3:t,s,k=a;need(-2048<=k<2048,'SIGNED_S');k%=4096
        elif f==4:s,t,k=a;need(-4096<=k<4096 and k%4==0,'SIGNED_B');k%=8192
        elif f==5:d,k=a;need(0<=k<2**20,'U')
        elif f==6:d,k=a;need(-2**20<=k<2**20 and k%4==0,'SIGNED_J');k%=2**21
        rec=[r['id'],d,s,t,k];need(reference(rec) is not None,'RECORD_UNREPRESENTABLE');records.append(rec)
    need(len(records)<=LIMIT,'RECORD_LIMIT');return records

def reference(r):
    """Bit-string concatenation reference, distinct from HLIR shifts/ORs.
    Registry is shared; this does not prove registry correctness.
    """
    if type(r) is not list or len(r)!=5 or any(type(v) is not int or not 0<=v<2**32 for v in r):return None
    oid,d,s,t,k=r
    if oid>=len(OPS) or max(d,s,t)>=32:return None
    f=OPS[oid]['format'];b=OPS[oid]['base'];fmt=lambda v,n:format(v,'0'+str(n)+'b')
    opcode=fmt(b%128,7);fun=fmt((b//4096)%8,3);d5,s5,t5=(fmt(v,5) for v in (d,s,t))
    if f==0:
        if k:return None
        bits=fmt(b//2**25,7)+t5+s5+fun+d5+opcode
    elif f in (1,2):
        if t or k >= (4096 if f==1 else 64):return None
        bits=fmt(k,12)+s5+fun+d5+opcode
    elif f==3:
        if d or k>=4096:return None
        imm=fmt(k,12);bits=imm[:7]+t5+s5+fun+imm[7:]+opcode
    elif f==4:
        if d or k>=8192 or k%4:return None
        imm=fmt(k,13);bits=imm[0]+imm[2:8]+t5+s5+fun+imm[8:12]+imm[1]+opcode
    elif f==5:
        if s or t or k>=2**20:return None
        bits=fmt(k,20)+d5+opcode
    elif f==6:
        if s or t or k>=2**21 or k%4:return None
        imm=fmt(k,21);bits=imm[0]+imm[10:20]+imm[9]+imm[1:9]+d5+opcode
    else:raise ValueError('FORMAT_REGISTRY')
    need(len(bits)==32,'WORD_WIDTH');return int(bits,2)

def stage0():
    raw=SOURCE.read_bytes();p=compile_hlir2(raw,TARGET)
    records=records_for(p['receipt']['instruction_plan']);decoded=decode_all(p['code'],64,True)
    need(records==records_for(decoded),'DECODED_RECORD_CORRESPONDENCE')
    need(b''.join(struct.pack('<I',reference(r)) for r in records)==p['code'],'REFERENCE_BYTES')
    return p,records

def model_encode(code,records,stack_bytes):
    m=Machine(code,TARGET,stack_bytes=stack_bytes);out=bytearray();steps=0
    for r in records:
        q=m.run(r,5,1);need(q['status_code']==0,'MODELED_ENCODER_REFUSAL');out.extend(struct.pack('<I',q['words'][0]));steps+=q['steps']
    return bytes(out),steps
