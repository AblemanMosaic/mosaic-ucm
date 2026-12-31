"""Direct structured RISC-V. Bounded stack value slots; inline acyclic calls.
Local execution-facing profile, NOT admitted CEIR. No external tools invoked.
"""
import struct
from mcct_g.lower import Emitter, PROFILES, B, word
from mcct.model import need,root
from mcct_common import digest
from ..model import parse, vector, UINT
from mcct_g.elf import build

MAX_FRAME=2032; MAX_CODE=131072

def width(t):return vector(t)[1] if vector(t) else 1

def scalar(t):return vector(t)[0] if vector(t) else t

def bits(t):return 1 if t=='bool' else UINT[t]

def abi_for(raw):
    d=parse(raw);fs=d['ir']['functions'];f=next(f for f in fs if f['name']==d['ir']['entry']);codes={'INPUT_TYPE_OR_RANGE':1,'INDEX_RANGE':2,'DIVISION_BY_ZERO':3,'SHIFT_RANGE':4,'ABI_LENGTH':5}
    for g in fs:
        for p in ('PRECONDITION_','POSTCONDITION_'):codes[p+g['name']]=len(codes)+1
    return {'schema':'mosaic.mcct.hlir2.word-buffer-abi.v1','ir_root':d['ir_root'],'input_words':sum(width(p['type']) for p in f['params']),'output_words':width(f['returns']),'params':f['params'],'returns':f['returns'],'status_codes':codes,'symbol':'mcct_entry','caller_obligation':'VALID_ALIGNED_BUFFERS_WITH_DECLARED_LENGTHS','standing':'INFORMATION_ONLY','authority_effect':'NONE'}

class Asm(Emitter):
    def jump(self,label,rd=0):self.emit('jal',rd,label)
    def load(self,d,a,k):self.emit('lwu' if self.xlen==64 else 'lw',d,a,k)
    def store(self,v,a,k):self.emit('sw',v,a,k)
    def finish(self):
        need(len(self.ops)*4<=MAX_CODE,'CODE_BUDGET');out=bytearray();rows=[]
        for i,(op,args) in enumerate(self.ops):
            pc=i*4
            if op in B:args=(*args[:2],self.labels[args[2]]-pc)
            if op=='jal':
                d,l=args;k=self.labels[l]-pc;need(k%4==0 and -1048576<=k<1048576,'JAL_RANGE');args=(d,k);v=k&0x1fffff;w=((v>>20)<<31)|(((v>>1)&1023)<<21)|(((v>>11)&1)<<20)|(((v>>12)&255)<<12)|(d<<7)|111
            elif op in ('lw','lwu'):
                d,a,k=args;need(-2048<=k<2048,'LOAD_OFFSET');w=((k&4095)<<20)|(a<<15)|((6 if op=='lwu' else 2)<<12)|(d<<7)|3
            elif op=='sw':
                v,a,k=args;need(-2048<=k<2048,'STORE_OFFSET');k&=4095;w=((k>>5)<<25)|(v<<20)|(a<<15)|(2<<12)|((k&31)<<7)|35
            elif op=='sltu':
                d,a,b=args;w=(b<<20)|(a<<15)|(3<<12)|(d<<7)|51
            elif op=='ecall':w=0x73
            else:w=word(op,args,self.xlen)
            out.extend(struct.pack('<I',w));rows.append({'offset':pc,'op':op,'args':list(args)})
        return bytes(out),rows

class Lower:
    def __init__(self,raw,target):
        need(target in PROFILES,'TARGET');self.d=parse(raw);self.abi=abi_for(raw);self.target=target;self.e=Asm(target);self.next=0;self.slots=[];self.fs={f['name']:f for f in self.d['ir']['functions']}
    def alloc(self,t):
        s=self.next;self.next+=4*width(t);need(self.next<=MAX_FRAME,'STACK_FRAME_BUDGET');self.slots.append({'offset':s,'words':width(t),'type':t});return (s,t)
    def ld(self,r,s,i=0):self.e.load(r,2,s[0]+4*i)
    def st(self,r,s,i=0):self.e.store(r,2,s[0]+4*i)
    def cp(self,d,s):
        need(d[1]==s[1],'COPY_TYPE')
        for i in range(width(s[1])):self.ld(14,s,i);self.st(14,d,i)
    def literal(self,t,n):
        s=self.alloc(t);self.e.const(14,int(n));self.st(14,s);return s
    def trim(self,r,t):
        b=bits(t)
        if b<self.e.xlen:self.e.emit('slli',r,r,self.e.xlen-b);self.e.emit('srli',r,r,self.e.xlen-b)
    def guard(self,op,a,b,reason):
        e=self.e;l=e.fresh();e.emit(op,a,b,l);e.emit('addi',10,0,self.abi['status_codes'][reason]);e.jump('exit');e.label(l)
    def falsejump(self,r,label):
        e=self.e;l=e.fresh();e.emit('bne',r,0,l);e.jump(label);e.label(l)
    def call(self,f,vs):
        env={p['name']:v for p,v in zip(f['params'],vs)};p=self.ev(f['requires'],env);self.ld(14,p);self.guard('bne',14,0,'PRECONDITION_'+f['name']);v=self.ev(f['body'],env);p=self.ev(f['ensures'],{**env,'result':v});self.ld(14,p);self.guard('bne',14,0,'POSTCONDITION_'+f['name']);return v
    def ev(self,n,env):
        op=n['op'];t=n['type'];e=self.e
        if op=='lit':return self.literal(t,n['value'])
        if op=='var':return env[n['name']]
        if op=='let':return self.ev(n['body'],{**env,n['name']:self.ev(n['value'],env)})
        if op=='if':
            c=self.ev(n['args'][0],env);r=self.alloc(t);no,end=e.fresh(),e.fresh();self.ld(14,c);self.falsejump(14,no);self.cp(r,self.ev(n['args'][1],env));e.jump(end);e.label(no);self.cp(r,self.ev(n['args'][2],env));e.label(end);return r
        if op=='fold':
            r=self.alloc(t);self.cp(r,self.ev(n['init'],env));i=self.literal('u32',0);head,end=e.fresh(),e.fresh();e.label(head);self.ld(14,i);e.const(15,n['count']);e.emit('sltu',14,14,15);self.falsejump(14,end);v=self.ev(n['step'],{**env,n['index']:i,n['acc']:r});self.cp(r,v);self.ld(14,i);e.emit('addi',14,14,1);self.st(14,i);e.jump(head);e.label(end);return r
        vs=[self.ev(a,env) for a in n['args']]
        if op=='call':return self.call(self.fs[n['function']],vs)
        r=self.alloc(t)
        if op=='vec':
            for j,s in enumerate(vs):self.ld(14,s);self.st(14,r,j)
            return r
        if op in ('get','set'):
            self.ld(14,vs[1]);e.const(15,width(vs[0][1]));self.guard('bltu',14,15,'INDEX_RANGE')
            if op=='set':self.cp(r,vs[0]);self.ld(14,vs[1])
            base=r if op=='set' else vs[0];e.emit('slli',14,14,2);e.emit('add',14,14,2);e.emit('addi',14,14,base[0]);
            if op=='get':e.load(15,14,0);self.st(15,r)
            else:self.ld(15,vs[2]);e.store(15,14,0)
            return r
        if op=='eq':
            e.emit('addi',16,0,0)
            for j in range(width(vs[0][1])):self.ld(14,vs[0],j);self.ld(15,vs[1],j);e.emit('xor',14,14,15);e.emit('or',16,16,14)
            e.emit('sltu',14,0,16);e.emit('xori',14,14,1);self.st(14,r);return r
        self.ld(14,vs[0]);
        if len(vs)>1:self.ld(15,vs[1])
        if op=='lt':e.emit('sltu',14,14,15)
        elif op in ('not','bnot'):e.emit('xori',14,14,1 if op=='not' else -1)
        elif op=='cast':pass
        elif op in ('shl','lshr'):
            e.const(16,bits(t));self.guard('bltu',15,16,'SHIFT_RANGE');e.emit('sll' if op=='shl' else 'srl',14,14,15)
        elif op in ('udiv','urem'):
            self.guard('bne',15,0,'DIVISION_BY_ZERO')
            if e.m:e.emit('divu' if op=='udiv' else 'remu',14,14,15)
            else:e.divsoft(14,14,15,op=='urem')
        elif op=='mul':
            if e.m:e.emit('mul',14,14,15)
            else:e.mulsoft(14,14,15)
        else:e.emit({'add':'add','sub':'sub','band':'and','bor':'or','bxor':'xor','and':'and','or':'or'}[op],14,14,15)
        self.trim(14,t);self.st(14,r);return r
    def compile(self):
        e=self.e;f=self.fs[self.d['ir']['entry']];a=self.abi;e.emit('addi',2,2,0) # patch frame after lowering
        e.const(14,a['input_words']);self.guard('beq',11,14,'ABI_LENGTH');e.const(14,a['output_words']);self.guard('beq',13,14,'ABI_LENGTH');vs=[];off=0
        for p in f['params']:
            t=p['type'];s=self.alloc(t);vs.append(s)
            for i in range(width(t)):
                e.load(14,10,off);off+=4
                if bits(scalar(t))<32:e.const(15,1<<bits(scalar(t)));self.guard('bltu',14,15,'INPUT_TYPE_OR_RANGE')
                self.st(14,s,i)
        r=self.call(f,vs)
        for j in range(width(r[1])):self.ld(14,r,j);e.store(14,12,j*4)
        e.emit('addi',10,0,0);e.label('exit');frame=(self.next+15)//16*16;need(frame<=MAX_FRAME,'STACK_FRAME_BUDGET');e.ops[0]=('addi',(2,2,-frame));e.emit('addi',2,2,frame);e.ret();code,plan=e.finish();obj,_,_=build([('mcct_entry',code)],e.xlen,e.m)
        execution_ir={'schema':'mosaic.mcct.hlir2.local-execution-ir.v1','semantic_root':self.d['ir_root'],'target':self.target,'abi':a,'memory_regions':[{'id':'input','access':'READ','bytes':4*a['input_words']},{'id':'output','access':'WRITE_ON_SUCCESS','bytes':4*a['output_words']},{'id':'frame','access':'LOCAL_READ_WRITE','bytes':frame,'alignment':16}],'value_slots':self.slots,'instructions':plan,'effects':[],'admission':'HELD_NOT_CANONICAL_CEIR'}
        return {'code':code,'object':obj,'abi':a,'execution_ir':execution_ir,'receipt':{'schema':'mosaic.mcct.hlir2.direct.riscv.local.v1','profile':self.target,'ir_root':self.d['ir_root'],'stack_bytes':frame,'execution_ir_root':root(execution_ir),'slots':self.slots,'code_bytes':len(code),'code_sha256':digest(code),'object_sha256':digest(obj),'instruction_plan':plan,'standing':'INFORMATION_ONLY','authority_effect':'NONE','ceir_admission':'HELD','effects':[],'function_strategy':'STATIC_INLINE_CALLS','memory':'BOUNDED_STACK_VALUES'}}

def compile_hlir2(raw,target):return Lower(raw,target).compile()
