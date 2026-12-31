"""Independent local AArch64 byte decoder for the emitted subset.
No host access, no external ISA conformance claim. Unsupported instructions refuse.
"""
import hashlib,struct
from mcct.model import need
from ..native.machine import Memory,INPUT,OUTPUT,STACK_TOP,SENTINEL
MASK=2**64-1

def sign(v,n):return v-(1<<n) if v&(1<<(n-1)) else v

def decode(w):
    d=w&31;s=(w>>5)&31;t=(w>>16)&31
    if w==0xd65f03c0:return ('ret',())
    if w&0xfc000000==0x14000000:return ('b',(sign(w&0x3ffffff,26)*4,))
    if w&0xff000010==0x54000000:
        c=w&15;need(c in (0,1,2,3),'ARM_CONDITION');return ('cond',(c,sign((w>>5)&0x7ffff,19)*4))
    k=w&0xffc00000
    if k in (0x91000000,0xd1000000):return ('addimm' if k==0x91000000 else 'subimm',(d,s,(w>>10)&4095))
    if k in (0xb9400000,0xb9000000):return ('ldr' if k==0xb9400000 else 'str',(d,s,4*((w>>10)&4095)))
    k=w&0xff800000
    if k in (0xd2800000,0xf2800000):return ('movz' if k==0xd2800000 else 'movk',(d,(w>>5)&65535,16*((w>>21)&3)))
    if k==0xd3000000 and w&(1<<22):return ('ubfm',(d,s,(w>>16)&63,(w>>10)&63))
    if w&0xffffffe0==0x9a9f27e0:return ('csetlo',(d,))
    if w&0xffe0fc00==0x8b206000:return ('addsp',(d,s,t))
    if w&0xffe08000==0x9b008000:return ('msub',(d,s,t,(w>>10)&31))
    if w&0xffe0fc00==0x9b007c00:return ('mul',(d,s,t))
    k=w&0xffe0fc00
    ops={0xeb000000:'subs',0x8b000000:'add',0xcb000000:'sub',0xca000000:'xor',0xaa000000:'or',0x8a000000:'and',0x9ac02000:'lslv',0x9ac02400:'lsrv',0x9ac00800:'udiv',0x2a000000:'or32'}
    need(k in ops,'ARM_UNKNOWN_WORD:'+hex(w));return (ops[k],(d,s,t))

class ArmMachine:
    def __init__(self,code,stack):
        need(type(code) is bytes and len(code)%4==0 and 0<len(code)<=262144,'ARM_CODE');self.stack=stack;self.code=code;self.ins=[decode(w[0]) for w in struct.iter_unpack('<I',code)]
        for i,(op,a) in enumerate(self.ins):
            if op in ('b','cond'):need(i*4+a[-1] in range(0,len(code),4),'ARM_BRANCH_TARGET')
    def run(self,words,ni,no,*,input_length=None,output_length=None):
        need(len(words)==ni and all(type(x) is int and 0<=x<2**32 for x in words) and 0<=ni<=256 and 1<=no<=32,'WORD_ABI')
        reg=[0x123456789abcdef0^i for i in range(31)];reg[:4]=[INPUT,ni if input_length is None else input_length,OUTPUT,no if output_length is None else output_length];before=reg[:];sp=STACK_TOP
        mem=Memory([(sp-self.stack,sp,'rw','stack'),(INPUT,INPUT+4*ni,'r','input'),(OUTPUT,OUTPUT+4*no,'w','output')],{**{INPUT+4*i:x for i,x in enumerate(words)},**{OUTPUT+4*i:SENTINEL for i in range(no)}})
        def rd(i,spok=False):return (sp if spok else 0) if i==31 else reg[i]
        def wr(i,v,spok=False):
            nonlocal sp
            if i==31:
                if spok:sp=v&MASK
            else:reg[i]=v&MASK
        pc=0;trace=hashlib.sha256();eq=lo=None;minsp=sp
        for step in range(1,1000001):
            need(pc in range(0,len(self.code),4),'ARM_PC');trace.update(struct.pack('<I',pc));op,a=self.ins[pc//4];nxt=pc+4
            if op=='ret':
                need(sp==STACK_TOP and reg[19:31]==before[19:31],'ARM_CALLEE_SAVE');status=reg[0]&0xffffffff;need(mem.output_writes==([] if status else [OUTPUT+4*i for i in range(no)]),'ARM_OUTPUT_PUBLICATION');return {'status_code':status,'words':[mem.words[OUTPUT+4*i] for i in range(no)],'steps':step,'pc_trace_sha256':trace.hexdigest(),'memory_reads':mem.reads,'memory_writes':mem.writes,'output_writes':len(mem.output_writes),'max_stack_bytes':STACK_TOP-minsp,'preserved_registers':True}
            if op=='b':nxt=pc+a[0]
            elif op=='cond':need(eq is not None,'ARM_FLAGS');nxt=pc+a[1] if (eq,not eq,not lo,lo)[a[0]] else nxt
            elif op=='csetlo':need(lo is not None,'ARM_FLAGS');wr(a[0],int(lo))
            elif op in ('addimm','subimm'):d,s,k=a;wr(d,rd(s,True)+(k if op=='addimm' else -k),True)
            elif op in ('ldr','str'):
                d,s,k=a;addr=rd(s,True)+k
                if op=='ldr':wr(d,mem.load(addr))
                else:mem.store(addr,rd(d))
            elif op in ('movz','movk'):
                d,v,k=a;wr(d,v<<k if op=='movz' else (rd(d)&~(65535<<k))|(v<<k))
            elif op=='ubfm':
                d,s,r,m=a;x=rd(s);wr(d,(x>>r)&((1<<(m-r+1))-1) if r<=m else (x&((1<<(m+1))-1))<<(64-r))
            elif op=='addsp':d,s,t=a;wr(d,rd(s,True)+rd(t),True)
            elif op=='msub':d,s,t,u=a;wr(d,rd(u)-rd(s)*rd(t))
            else:
                d,s,t=a;x,y=rd(s),rd(t)
                if op=='subs':eq=x==y;lo=x<y;wr(d,x-y)
                else:wr(d,{'add':lambda:x+y,'sub':lambda:x-y,'xor':lambda:x^y,'or':lambda:x|y,'and':lambda:x&y,'or32':lambda:(x|y)&0xffffffff,'lslv':lambda:x<<(y%64),'lsrv':lambda:x>>(y%64),'mul':lambda:x*y,'udiv':lambda:x//y if y else 0}[op]())
            need(STACK_TOP-self.stack<=sp<=STACK_TOP and sp%16==0,'ARM_STACK');minsp=min(minsp,sp);pc=nxt
        raise ValueError('ARM_STEP_BUDGET')
