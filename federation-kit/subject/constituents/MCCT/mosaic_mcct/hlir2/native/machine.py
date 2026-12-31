"""Bounded instruction-byte model for structured RISC-V. No host syscalls.
Memory regions are enforced in this model, not a physical sandbox claim.
"""
import hashlib,struct
from mcct_g.machine import decode as arithmetic_decode, sx
from mcct.model import need
from ..model import vector, UINT, check_inputs
from mcct_g.lower import PROFILES

SENTINEL=0xdeadbeef; STACK_TOP=0x400000; INPUT=0x200000; OUTPUT=0x300000; RETURN=0x1000000

def decode(w,xlen,m):
    opc=w&127;rd=(w>>7)&31;f=(w>>12)&7;a=(w>>15)&31;b=(w>>20)&31
    if opc==3 and (f==2 or (f==6 and xlen==64)):return ('lw' if f==2 else 'lwu',[rd,a,sx(w>>20,12)])
    if opc==35 and f==2:return ('sw',[b,a,sx(((w>>25)<<5)|rd,12)])
    if opc==51 and f==3 and w>>25==0:return ('sltu',[rd,a,b])
    if opc==111:
        v=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12);return ('jal',[rd,sx(v,21)])
    if w==0x73:return ('ecall',[])
    return arithmetic_decode(w,xlen,m)

def decode_all(code,xlen,m):
    need(type(code) is bytes and code and len(code)%4==0 and len(code)<=262144,'CODE_SHAPE');rows=[]
    for i in range(0,len(code),4):
        op,a=decode(int.from_bytes(code[i:i+4],'little'),xlen,m)
        if op in ('beq','bne','bltu','bgeu','jal'):need(i+a[-1] in range(0,len(code),4),'BRANCH_TARGET')
        rows.append({'offset':i,'op':op,'args':a})
    return rows

def flatten(abi,values):
    check_inputs({'params':abi['params']},values);return [int(v) for p in abi['params'] for v in (values[p['name']] if vector(p['type']) else [values[p['name']]])]

def outcome(abi,status,words):
    if status:
        reasons={v:k for k,v in abi['status_codes'].items()};need(status in reasons,'NATIVE_STATUS');return {'status':'REFUSED','reason':reasons[status]}
    t=abi['returns'];v=vector(t);base=v[0] if v else t;need(len(words)==abi['output_words'] and all(type(x) is int and 0<=x<(2 if base=='bool' else 1<<UINT[base]) for x in words),'NATIVE_OUTPUT_TYPE');vs=[bool(x) if base=='bool' else x for x in words];return {'status':'OK','value':vs if v else vs[0]}

class Memory:
    def __init__(self,regions,initial):
        self.regions=regions;self.words=dict(initial);self.reads=0;self.writes=0;self.output_writes=[];self.stack_low=min(s for s,e,perm,k in regions if k=='stack')
    def access(self,addr,mode):
        need(addr%4==0,'UNALIGNED_MEMORY');match=[k for s,e,p,k in self.regions if s<=addr and addr+4<=e and mode in p];need(len(match)==1,'REGION_ACCESS_REFUSED');return match[0]
    def load(self,addr):
        self.access(addr,'r');need(addr in self.words,'UNINITIALIZED_MEMORY');self.reads+=1;return self.words[addr]
    def store(self,addr,v):
        k=self.access(addr,'w');self.writes+=1;self.words[addr]=v&0xffffffff
        if k=='output':self.output_writes.append(addr)

class Machine:
    def __init__(self,code,target,*,stack_bytes=2032,executable=False):
        self.xlen,self.m,*_=PROFILES[target];self.rows=decode_all(code,self.xlen,self.m);self.code=code;self.stack_bytes=stack_bytes;self.executable=executable
        if not executable:need(all(r['op']!='ecall' and (r['op']!='jal' or r['args'][0]==0) for r in self.rows),'FUNCTION_EFFECT_PROFILE')
    def run(self,words,ni,no,seed=0,*,input_length=None,output_length=None):
        need(all(type(v) is int and 0<=v<2**32 for v in words) and len(words)==ni and 0<=ni<=256 and 1<=no<=32,'WORD_ABI');mask=(1<<self.xlen)-1
        reg=[(0x9e3779b9*(i+1)+seed*0x123456789)&mask for i in range(32)];reg[0]=0;reg[1]=RETURN;reg[2]=STACK_TOP;reg[10:14]=[INPUT,ni if input_length is None else input_length,OUTPUT,no if output_length is None else output_length];before=reg.copy()
        stack_low=STACK_TOP-self.stack_bytes;regions=[(stack_low,STACK_TOP,'rw','stack')];init={}
        if not self.executable:
            regions.extend([(INPUT,INPUT+4*ni,'r','input'),(OUTPUT,OUTPUT+4*no,'w','output')]);init.update({INPUT+4*i:v for i,v in enumerate(words)});init.update({OUTPUT+4*i:SENTINEL for i in range(no)})
        mem=Memory(regions,init);pc=0;steps=0;trace=hashlib.sha256();stdout=b'';events=[];minsp=STACK_TOP
        while steps<1000000:
            need(pc%4==0 and 0<=pc<len(self.code),'PC_OUTSIDE');row=self.rows[pc//4];op=row['op'];a=row['args'];steps+=1;trace.update(struct.pack('<I',pc));nextpc=pc+4
            if op=='jalr':
                need(a==[0,1,0],'RETURN_OP');dest=reg[1]&~1
                if dest==RETURN and not self.executable:
                    need(all(reg[i]==before[i] for i in [1,2,3,4,8,9,*range(18,28)]),'CALLEE_SAVE');status=reg[10];out=[mem.words[OUTPUT+4*i] for i in range(no)];need(mem.output_writes==([] if status else [OUTPUT+4*i for i in range(no)]),'PUBLICATION_BOUNDARY');return {'status_code':status,'words':out,'steps':steps,'pc_trace_sha256':trace.hexdigest(),'memory_reads':mem.reads,'memory_writes':mem.writes,'output_writes':len(mem.output_writes),'max_stack_bytes':STACK_TOP-minsp,'preserved_registers':True}
                nextpc=dest
            elif op=='jal':
                if a[0]:reg[a[0]]=pc+4
                nextpc=pc+a[1]
            elif op in ('beq','bne','bltu','bgeu'):
                x,y=reg[a[0]],reg[a[1]];cond={'beq':x==y,'bne':x!=y,'bltu':x<y,'bgeu':x>=y}[op]
                if cond:nextpc=pc+a[2]
            elif op=='sw':mem.store((reg[a[1]]+a[2])&mask,reg[a[0]])
            elif op=='ecall':
                need(self.executable,'UNDECLARED_EFFECT');sysno=reg[17]
                if sysno==64:
                    addr=reg[11];n=reg[12];need(reg[10]==1 and n==4*(1+no) and not events and addr%4==0 and stack_low<=addr and addr+n<=STACK_TOP,'FIXTURE_WRITE_SCOPE');stdout=b''.join(struct.pack('<I',mem.load(addr+i)) for i in range(0,n,4));events.append({'effect':'SIMULATED_WRITE_STDOUT','bytes':n,'sha256':hashlib.sha256(stdout).hexdigest()});reg[10]=n
                elif sysno==93:
                    need(len(events)==1 and reg[10]==0,'FIXTURE_EXIT_SCOPE');events.append({'effect':'SIMULATED_EXIT','status':0});return {'stdout_hex':stdout.hex(),'steps':steps,'events':events,'pc_trace_sha256':trace.hexdigest(),'max_stack_bytes':STACK_TOP-minsp}
                else:raise ValueError('SYSCALL_NOT_IN_FIXTURE_PROFILE')
            else:
                d=a[0]
                if op in ('lw','lwu'):
                    v=mem.load((reg[a[1]]+a[2])&mask);v=sx(v,32) if op=='lw' else v
                elif op=='lui':v=sx(a[1]<<12,32)
                elif op in ('addi','andi','xori','slli','srli'):
                    x=reg[a[1]];k=a[2];v={'addi':lambda:x+k,'andi':lambda:x&k,'xori':lambda:x^k,'slli':lambda:x<<k,'srli':lambda:x>>k}[op]()
                else:
                    x,y=reg[a[1]],reg[a[2]];v={'add':lambda:x+y,'sub':lambda:x-y,'xor':lambda:x^y,'or':lambda:x|y,'and':lambda:x&y,'sll':lambda:x<<(y&(self.xlen-1)),'srl':lambda:x>>(y&(self.xlen-1)),'mul':lambda:x*y,'divu':lambda:x//y if y else mask,'remu':lambda:x%y if y else x,'sltu':lambda:int(x<y)}[op]()
                if d:reg[d]=v&mask
            reg[0]=0;need(stack_low<=reg[2]<=STACK_TOP and reg[2]%16==0,'STACK_POINTER_BOUNDARY');minsp=min(minsp,reg[2]);pc=nextpc
        raise ValueError('STEP_BUDGET')
