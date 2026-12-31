"""Direct x86-64 Linux emission for HLIR-SH1. No assembler/compiler/linker.
Private internal calling convention: r12 arena base, r13 logical input length,
r14 shared fuel; other caller-saved registers plus rbp/rsp local frames.
No arbitrary addresses or system calls in authored HLIR. Entry owns fd0/fd1 only.
"""
import struct
from mcct_common import digest,need
from mcct.model import root
from .model import parse,WIDTH,MAX_STACK,STATUSES,SH2_PROFILE,SH2_STACK
from ..hlir2.portable.application import Entry,executable

class Emitter(Entry):
    def __init__(self):super().__init__();self.serial=0
    def fresh(self):self.serial+=1;return 'L'+str(self.serial)
    def push(self,r):self.rex(False,0,r);self.raw(0x50+(r&7))
    def pop(self,r):self.rex(False,0,r);self.raw(0x58+(r&7))
    def m64(self,op,r,base,k):
        self.rex(True,r,base);self.raw(op,0x80|((r&7)<<3)|(base&7))
        if base&7==4:self.raw(0x24)
        self.b.extend(struct.pack('<i',k))
    def load8(self,d,base,k):
        self.rex(False,d,base);self.raw(0x0f,0xb6,0x80|((d&7)<<3)|(base&7))
        if base&7==4:self.raw(0x24)
        self.b.extend(struct.pack('<i',k))
    def store8(self,r,base,k):
        self.rex(False,r,base);self.raw(0x88,0x80|((r&7)<<3)|(base&7))
        if base&7==4:self.raw(0x24)
        self.b.extend(struct.pack('<i',k))
    def scale(self,r,k):
        self.rex(True,r,r);self.raw(0x69,0xc0|((r&7)<<3)|(r&7));self.b.extend(struct.pack('<i',k))
    def norm(self,t):
        if t=='u8':self.imm(4,0,255)
        elif t=='u32':self.rr(0x89,0,0,False)
    def setcc(self,cc):self.raw(0x0f,cc,0xc0,0x0f,0xb6,0xc0)
    def tick(self):self.test(14);self.jcc(0x84,'halt8');self.imm(5,14,1)
    def layout(self,ir):
        pos=0;out={}
        for r in ir['region_order']:
            a=ir['regions'][r];out[r]={'base':pos,'stride':8*len(a['fields']),'fields':{n:8*i for i,(n,t) in enumerate(a['fields'])},'capacity':a['cap']};pos+=out[r]['stride']*a['cap']
        return out,pos

def build(raw):
    p=parse(raw);ir=p['ir'];e=Emitter();layout,arena=e.layout(ir);ni=ir['regions']['input']['cap'];no=ir['regions']['output']['cap'];rawbase=arena;frame=(arena+max(ni+1,no)+15)//16*16
    funcs={};stack_bound=0
    def count_loops(body):return sum((1+count_loops(s['body'])) if s['op']=='while' else (count_loops(s['yes'])+count_loops(s['no'])) if s['op']=='if' else 0 for s in body)
    def nodes(x):return (1+sum(nodes(v) for v in x.values())) if isinstance(x,dict) else sum(nodes(v) for v in x) if isinstance(x,list) else 0
    for n in ir['function_order']:
        f=ir['functions'][n];vs=f['params']+f['locals'];nloops=count_loops(f['body']);size=(8*(len(vs)+nloops)+15)//16*16
        # Sum all acyclic frames, call addresses, and a conservative bound for
        # all expression temporary pushes. Internal calls need no external ABI.
        stack_bound+=size+16+8*nodes(f['body'])
        funcs[n]={'slots':{v:-8*(i+1) for i,(v,t) in enumerate(vs)},'frame':size,'loops':nloops,'next':len(vs)}
    need(stack_bound<=(SH2_STACK if ir['schema']==SH2_PROFILE else MAX_STACK),'SH_STACK_BUDGET')
    def halt(n):e.j('halt'+str(n))
    def addr(r,f):
        a=layout[r];e.mov(1,13) if r=='input' else e.const(1,a['capacity']);e.cmp(0,1);e.jcc(0x83,'halt4');e.scale(0,a['stride']);e.add(0,12);off=a['base']+a['fields'][f]
        if off:e.imm(0,0,off)
    def X(x,slots):
        op=x['op'];t=x['t'];a=x.get('args',[])
        if op=='lit':e.const(0,x['v']);return
        if op=='var':e.m64(0x8b,0,5,slots[x['v']]);return
        if op=='len':e.mov(0,13);return
        if op=='cap':e.const(0,layout[x['region']]['capacity']);return
        if op=='get':X(a[0],slots);addr(x['region'],x['field']);e.m64(0x8b,0,0,0);return
        if op=='call':
            for y in a:X(y,slots);e.push(0)
            regs=[7,6,2,1,8,9]
            for r in reversed(regs[:len(a)]):e.pop(r)
            e.branch(b'\xe8','fn_'+x['function']);return
        if len(a)==1:
            X(a[0],slots)
            if op=='not':e.imm(6,0,1)
            elif op=='bnot':e.raw(0x48,0xf7,0xd0)
            else:need(op=='cast','SH_NATIVE_UNARY')
            e.norm(t);return
        X(a[0],slots);e.push(0);X(a[1],slots);e.mov(1,0);e.pop(0)
        if op in ('eq','lt'):e.cmp(0,1);e.setcc(0x94 if op=='eq' else 0x92);return
        if op in ('udiv','urem'):
            e.test(1);e.jcc(0x84,'halt6');e.zero(2);e.raw(0x48,0xf7,0xf1)
            if op=='urem':e.mov(0,2)
        elif op in ('shl','lshr'):
            e.imm(7,1,WIDTH[t]);e.jcc(0x83,'halt7');e.raw(0x48,0xd3,0xe0 if op=='shl' else 0xe8)
        elif op=='mul':e.raw(0x48,0x0f,0xaf,0xc1)
        else:e.rr({'add':1,'sub':0x29,'band':0x21,'and':0x21,'bor':9,'or':9,'bxor':0x31}[op],0,1)
        e.norm(t)
    def B(body,f):
        info=funcs[f];slots=info['slots']
        for s in body:
            e.tick();op=s['op']
            if op=='assign':X(s['e'],slots);e.m64(0x89,0,5,slots[s['var']])
            elif op=='put':X(s['index'],slots);addr(s['region'],s['field']);e.push(0);X(s['e'],slots);e.pop(1);e.m64(0x89,0,1,0)
            elif op=='if':
                no,end=e.fresh(),e.fresh();X(s['e'],slots);e.test(0);e.jcc(0x84,no);B(s['yes'],f);e.j(end);e.label(no);B(s['no'],f);e.label(end)
            elif op=='while':
                info['next']+=1;off=-8*info['next'];start,end=e.fresh(),e.fresh();e.zero(0);e.m64(0x89,0,5,off);e.label(start);e.tick();X(s['e'],slots);e.test(0);e.jcc(0x84,end);e.m64(0x8b,0,5,off);e.imm(7,0,s['limit']);e.jcc(0x83,'halt9');e.imm(0,0,1);e.m64(0x89,0,5,off);B(s['body'],f);e.j(start);e.label(end)
            elif op=='require':X(s['e'],slots);e.test(0);e.jcc(0x84,'halt10')
            elif op=='return':X(s['e'],slots);e.j('ret_'+f)
            else:raise ValueError('SH_NATIVE_STMT')
    # Entry envelope: clear typed cells, read up to capacity+1, unpack bytes.
    e.imm(5,4,frame);e.mov(12,4);e.mov(7,12);e.zero(0);e.const(1,arena//8);e.raw(0xfc,0xf3,0x48,0xab);e.zero(13)
    e.label('read');e.zero(7);e.addr(6,12,rawbase);e.add(6,13);e.const(2,ni+1);e.sub(2,13);e.syscall(0);e.test(0);e.jcc(0x88,'halt3');e.jcc(0x84,'read_done');e.add(13,0);e.imm(7,13,ni+1);e.jcc(0x84,'halt2');e.j('read')
    e.label('read_done');e.zero(3);e.label('unpack');e.cmp(3,13);e.jcc(0x83,'compute');e.addr(0,12,rawbase);e.add(0,3);e.load8(2,0,0);e.mov(0,3);e.scale(0,8);e.add(0,12);e.m64(0x89,2,0,0);e.imm(0,3,1);e.j('unpack')
    e.label('compute');e.const(14,ir['fuel']);e.branch(b'\xe8','fn_'+ir['entry']);e.imm(7,0,no);e.jcc(0x87,'halt11');e.mov(15,0);e.zero(3)
    e.label('pack');e.cmp(3,15);e.jcc(0x83,'write_start');e.mov(0,3);e.scale(0,8);e.add(0,12);e.m64(0x8b,2,0,layout['output']['base']);e.addr(0,12,rawbase);e.add(0,3);e.store8(2,0,0);e.imm(0,3,1);e.j('pack')
    e.label('write_start');e.zero(3);e.label('write');e.cmp(3,15);e.jcc(0x83,'halt0');e.const(7,1);e.addr(6,12,rawbase);e.add(6,3);e.mov(2,15);e.sub(2,3);e.syscall(1);e.test(0);e.jcc(0x8e,'halt3');e.add(3,0);e.j('write')
    for k in STATUSES:e.label('halt'+str(k));e.const(7,k);e.syscall(60);e.raw(0x0f,0x0b)
    ranges={}
    for n in ir['function_order']:
        info=funcs[n];f=ir['functions'][n];e.label('fn_'+n);start=len(e.b);e.push(5);e.mov(5,4)
        if info['frame']:e.imm(5,4,info['frame'])
        for reg,(v,t) in zip([7,6,2,1,8,9],f['params']):e.m64(0x89,reg,5,info['slots'][v])
        e.zero(0)
        for v,t in f['locals']:e.m64(0x89,0,5,info['slots'][v])
        B(f['body'],n);need(info['next']==len(info['slots'])+info['loops'],'SH_LOOP_SLOT');e.label('ret_'+n);e.mov(4,5);e.pop(5);e.raw(0xc3);ranges[n]=[start,len(e.b)-start]
    code=e.finish();elf=executable(code)
    return {'elf':elf,'code':code,'receipt':{'schema':'mosaic.mcct.selfhost.native.v1','profile':ir['schema'],'source_sha256':p['source_sha256'],'ir_root':p['ir_root'],'elf_sha256':digest(elf),'code_sha256':digest(code),'code_bytes':len(code),'elf_bytes':len(elf),'arena_bytes':arena,'entry_frame_bytes':frame,'conservative_call_stack_bytes':stack_bound,'regions':layout,'function_regions':{n:{'offset':o,'bytes':s,'sha256':digest(code[o:o+s])} for n,(o,s) in ranges.items()},'fuel':ir['fuel'],'effects':{'read_fd':0,'write_fd':1,'exit':True,'other_effects':'UNSUPPORTED','live_ugk_grant':'HELD','staged_publication':True,'io_failure_atomicity':'NOT_ESTABLISHED'},'external_tools_on_emission':False,'canonical_mcir_ceir':'HELD','standing':'INFORMATION_ONLY','authority_effect':'NONE'}}
