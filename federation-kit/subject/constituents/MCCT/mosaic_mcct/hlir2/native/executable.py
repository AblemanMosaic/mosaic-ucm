"""Direct Linux-user fixture executable envelope (not arbitrary process I/O).
No external linker. Fixture words embedded; one stdout record, then exit.
Emission and modeled execution do not grant permission to run on a host.
"""
import struct
from mcct.model import need
from mcct_common import digest
from .lower import Asm, compile_hlir2, PROFILES
from .machine import flatten, Machine, SENTINEL, outcome

BASE=0x10000; OFFSET=0x1000

def executable_elf(code,xlen):
    p64=xlen==64;eh=64 if p64 else 52;ph=56 if p64 else 32
    size=OFFSET+len(code);ident=b'\x7fELF'+bytes([2 if p64 else 1,1,1,0])+b'\0'*8
    header=ident+struct.pack('<HHIQQQIHHHHHH' if p64 else '<HHIIIIIHHHHHH',2,243,1,BASE+OFFSET,eh,0,0,eh,ph,2,0,0,0)
    if p64:
        prog=struct.pack('<IIQQQQQQ',1,5,0,BASE,BASE,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)
    else:
        prog=struct.pack('<IIIIIIII',1,0,BASE,BASE,size,size,5,4096)+struct.pack('<IIIIIIII',0x6474e551,0,0,0,0,0,6,16)
    return (header+prog).ljust(OFFSET,b'\0')+code

def load_fixture(raw,xlen):
    # Parse actual header/segment rather than accepting a claimed text offset.
    need(raw[:7]==b'\x7fELF'+bytes([2 if xlen==64 else 1,1,1]),'EXEC_ELF');p64=xlen==64
    f=struct.unpack_from('<HHIQQQIHHHHHH' if p64 else '<HHIIIIIHHHHHH',raw,16);typ,arch,version,entry,phoff,shoff,flags,eh,phsize,phnum,*_=f
    need((typ,arch,version,phnum)==(2,243,1,2) and phoff==eh and shoff==0 and flags==0,'EXEC_HEADER');p=struct.unpack_from('<IIQQQQQQ' if p64 else '<IIIIIIII',raw,phoff)
    if p64:kind,perm,off,va,pa,size,memsz,align=p
    else:kind,off,va,pa,size,memsz,perm,align=p
    need(kind==1 and perm==5 and off==0 and size==memsz==len(raw) and va==pa==BASE and align==4096 and entry-va==OFFSET,'EXEC_SEGMENT')
    return raw[entry-va:]

def build_fixture(raw,target,values):
    o=compile_hlir2(raw,target);a=o['abi'];w=flatten(a,values);ni,no=a['input_words'],a['output_words'];prefix_bytes=4*(ni+1+no);frame=(prefix_bytes+15)//16*16;e=Asm(target)
    need(frame<=2032,'FIXTURE_FRAME');e.emit('addi',2,2,-frame)
    for i,v in enumerate(w):e.const(14,v);e.store(14,2,i*4)
    e.const(14,SENTINEL)
    for i in range(no):e.store(14,2,4*(ni+1+i))
    e.emit('addi',10,2,0);e.const(11,ni);e.emit('addi',12,2,4*(ni+1));e.const(13,no);e.jump('entry',1)
    e.store(10,2,4*ni);e.const(10,1);e.emit('addi',11,2,4*ni);e.const(12,4*(1+no));e.const(17,64);e.emit('ecall')
    # A short/failed write is observable as process exit 1; no silent success.
    e.const(14,4*(1+no));done=e.fresh();e.emit('beq',10,14,done);e.const(10,1);e.const(17,93);e.emit('ecall');e.label(done);e.const(10,0);e.const(17,93);e.emit('ecall');e.label('entry');prefix,_=e.finish();code=prefix+o['code'];xlen=PROFILES[target][0];elf=executable_elf(code,xlen)
    return {'elf':elf,'code':code,'abi':a,'receipt':{'schema':'mosaic.mcct.hlir2.fixture-executable.v1','profile':target,'ir_root':a['ir_root'],'input_words':w,'output_words':no,'function_code_sha256':digest(o['code']),'code_sha256':digest(code),'elf_sha256':digest(elf),'fixture_frame':frame,'function_frame':o['receipt']['stack_bytes'],'entry_offset':len(prefix),'declared_effects':['WRITE_ONE_BINARY_STDOUT_RECORD','EXIT'],'runtime_effects':'LOCAL_MODEL_ONLY','real_execution':'HELD_EXTERNAL_AUTHORIZATION_AND_TARGET','standing':'INFORMATION_ONLY','authority_effect':'NONE'}}

def execute_fixture(o):
    a=o['abi'];r=o['receipt'];code=load_fixture(o['elf'],PROFILES[r['profile']][0]);need(digest(code)==r['code_sha256'],'EXEC_CODE_HASH');m=Machine(code,r['profile'],stack_bytes=r['fixture_frame']+r['function_frame'],executable=True);v=m.run(r['input_words'],a['input_words'],a['output_words']);b=bytes.fromhex(v['stdout_hex']);words=struct.unpack('<'+'I'*(1+a['output_words']),b);need(not words[0] or list(words[1:])==[SENTINEL]*a['output_words'],'REFUSAL_PUBLICATION');return {**v,'outcome':outcome(a,words[0],list(words[1:]))}
