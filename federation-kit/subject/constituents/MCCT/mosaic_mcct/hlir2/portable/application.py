"""Direct, bounded x86-64 Linux-user ASCII stream fixture application.
Only fd0 read, fd1 write, exit; no paths, no other syscalls. This is a proposed
runtime envelope, not an UGK grant or production effect mediation.
"""
import struct
from mcct_common import ROOT,digest
from mcct.model import need
from .lower import compile_portable,X86

LIMIT=4096; FRAME=4176; WORD_IN=4112; WORD_OUT=4144
SOURCE=ROOT/'fixtures/hlir3/ascii_upper.hlir'

class Entry(X86):
    def __init__(self):self.b=bytearray();self.fix=[];self.labels={}
    def label(self,k):self.labels[k]=len(self.b)
    def j(self,k):self.branch(b'\xe9',k)
    def jcc(self,c,k):self.branch(bytes([15,c]),k)
    def syscall(self,n):self.const(0,n);self.raw(15,5)
    def addr(self,d,s,k):self.mov(d,s);self.imm(0,d,k)
    def cmp(self,a,b):self.rr(0x39,a,b)
    def test(self,r):self.rr(0x85,r,r)
    def zero(self,r):self.rr(0x31,r,r,False)
    def byte_load(self,base,k):self.rex(False,0,base);self.raw(0x0f,0xb6,0x80|(base&7));self.b.extend(struct.pack('<i',k))
    def byte_store(self,base,k):self.rex(False,0,base);self.raw(0x88,0x80|(base&7));self.b.extend(struct.pack('<i',k))
    def add(self,d,s):self.rr(1,d,s)
    def sub(self,d,s):self.rr(0x29,d,s)

def executable(code):
    base=0x400000;off=4096;eh=b'\x7fELF\x02\x01\x01'+bytes(9)+struct.pack('<HHIQQQIHHHHHH',2,62,1,base+off,64,0,0,64,56,2,0,0,0)
    ph=struct.pack('<IIQQQQQQ',1,5,0,base,base,off+len(code),off+len(code),4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)
    return eh+ph+bytes(off-len(eh)-len(ph))+code

def build_upper():
    p=compile_portable(SOURCE.read_bytes(),'x86_64_sysv');e=Entry();e.imm(5,4,FRAME);e.mov(12,4);e.zero(13)
    e.label('read');e.zero(7);e.mov(6,12);e.add(6,13);e.const(2,LIMIT+1);e.sub(2,13);e.syscall(0);e.test(0);e.jcc(0x88,'iofail');e.jcc(0x84,'read_done');e.add(13,0);e.imm(7,13,LIMIT+1);e.jcc(0x84,'budget');e.j('read')
    e.label('read_done');e.mov(3,12);e.add(3,13);e.zero(0)
    for i in range(8):e.byte_store(3,i)
    e.zero(14);e.label('chunk');e.cmp(14,13);e.jcc(0x83,'write_start');e.mov(3,12);e.add(3,14)
    for i in range(8):e.byte_load(3,i);e.mem(0x89,0,12,WORD_IN+4*i)
    e.addr(7,12,WORD_IN);e.const(6,8);e.addr(2,12,WORD_OUT);e.const(1,8);e.branch(b'\xe8','kernel');e.test(0);e.jcc(0x85,'compute')
    for i in range(8):e.mem(0x8b,0,12,WORD_OUT+4*i);e.byte_store(3,i)
    e.imm(0,14,8);e.j('chunk')
    e.label('write_start');e.zero(14);e.label('write');e.cmp(14,13);e.jcc(0x83,'success');e.const(7,1);e.mov(6,12);e.add(6,14);e.mov(2,13);e.sub(2,14);e.syscall(1);e.test(0);e.jcc(0x8e,'iofail');e.add(14,0);e.j('write')
    for label,status in [('success',0),('budget',2),('iofail',3),('compute',4)]:
        e.label(label);e.const(7,status);e.syscall(60);e.raw(0x0f,0x0b)
    e.label('kernel');e.b.extend(p['code']);code=e.finish();image=executable(code)
    return {'elf':image,'code':code,'receipt':{'schema':'mosaic.mcct.hlir2.upper-linux-fixture.v1','semantic_identity':'CAPABILITY.TEXT.ASCII_UPPERCASE_FILE_TRANSFORM.V1','semantic_root':p['abi']['ir_root'],'kernel_sha256':digest(p['code']),'kernel_offset':e.labels['kernel'],'kernel_size':len(p['code']),'code_sha256':digest(code),'elf_sha256':digest(image),'input_limit':LIMIT,'effect_profile':{'read_fd':0,'write_fd':1,'exit':True,'other_effects':'NOT_IMPLEMENTED'},'exit_codes':{'0':'OK','2':'INPUT_LIMIT','3':'IO_ERROR','4':'COMPUTATION_REFUSED'},'no_output_before_complete_transform':True,'authority_effect':'NONE','standing':'INFORMATION_ONLY','live_ugk_grant':'HELD','external_tools_on_emission':False}}
