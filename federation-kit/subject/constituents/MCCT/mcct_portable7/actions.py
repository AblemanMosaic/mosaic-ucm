"""Symbolic machine-action transport, with no emitted instruction words as input.
The checked-IR traversal, stack-slot assignment and runtime policy are inherited;
actual target instruction expansion and relocation coordinates are produced by HLIR.
"""
import struct
from pathlib import Path
from mcct_general2 import frontend as f, source_oracle as oracle
from mcct_portable5 import emit
from mcct_portable6 import plan
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'fixtures/maturity5r6/pencode.hlir'
MAGIC=b'MCCTPA01'; MAX_INPUT=524288; MAX_WORDS=131072; MASK=(1<<64)-1
OPS=('add','sub','mul','band','bor','bxor','shl','lshr')
CONDS=('eq','ne','ult','uge')
CONFIG={'entry':['pencode','main'],'resource_envelope':f.JOURNAL_ENVELOPE,'limits':dict(fuel=500_000_000,heap_cells=1000000,allocations=8,call_depth=32,loop_limit=524288,input_max=MAX_INPUT)}
REFUSED={'status':'REFUSED','reason':'REQUIRE'}

def make():
    src=SOURCE.read_bytes();return f.link([f.compile_module(src)],CONFIG),oracle.check_sources([src],CONFIG)

class Actions:
    """Recorder with the inherited Lower/Runtime method surface, not an Encoder.
    No instruction words, assembly text, byte offsets or relocation arithmetic.
    """
    def __init__(self,target):
        emit.need(target in emit.TARGETS,'TARGET');self.target=target;self.arm=target=='aarch64'
        self.reg=list(range(8)) if self.arm else list(range(10,18));self.g=19 if self.arm else 18;self.lr=30 if self.arm else 1;self.sp=31 if self.arm else 2;self.zero=31 if self.arm else 0
        self.rows=[];self.labels={};self.serial=0
    def a(self,k,d=0,s=0,t=0,v=0):self.rows.append((k,d,s,t,v))
    def label(self,n):emit.need(n not in self.labels,'DUPLICATE_LABEL');self.labels[n]=len(self.rows)
    def new(self):self.serial+=1;return '.Lmcct'+str(self.serial)
    def const(self,d,n):self.a(1,d,v=n)
    def imm(self,d,s,k):self.a(2,d,s,v=k&MASK)
    def copy(self,d,s):self.imm(d,s,0)
    def bin(self,op,d,s,t):self.a(3,d,s,t,OPS.index(op))
    def mem(self,write,d,s,k):self.a(5 if write else 4,d,s,v=k)
    def slot(self,write,d,s,k):self.a(7 if write else 6,d,s,v=k)
    def address(self,d,s,k):self.a(8,d,s,v=k)
    def stack_adjust(self,k):
        if k:self.a(9,v=k&MASK)
    def byte(self,write,d,s):self.a(11 if write else 10,d,s)
    def branch(self,op,s,t,n):self.a(12,CONDS.index(op),s,t,n)
    def jump(self,n):self.a(13,v=n)
    def call(self,n):self.a(14,v=n)
    def syscall(self,n):self.a(15,v=n)
    def ret(self):self.a(16)
    def merge(self,part,prefix):
        off=len(self.rows);ren=lambda n:prefix+n if n.startswith('.Lmcct') else n
        for n,k in part.labels.items():emit.need(ren(n) not in self.labels,'LABEL');self.labels[ren(n)]=off+k
        self.rows.extend((k,d,s,t,ren(v) if isinstance(v,str) else v) for k,d,s,t,v in part.rows)
    def finish(self):return [(k,d,s,t,self.labels[v] if isinstance(v,str) else v) for k,d,s,t,v in self.rows]

def packet(machine,rows,data):
    raw=MAGIC+struct.pack('<4I',machine,len(rows),data,0)+b''.join(struct.pack('<BBBBQ',*r) for r in rows)
    emit.need(len(raw)<=MAX_INPUT,'ACTION_INPUT_ENVELOPE');return raw

def lower(image,target):
    """Same checked expression traversal, but all machine actions are symbolic.
    Stack slot assignment and frame size calculation are still hosted.
    """
    image=f.validate_image(image);l=image['config']['limits'];lay=emit.layout(l);entry=image['config']['entry'];ret=next(o['functions'][entry[1]]['returns'] for o in image['objects'] if o['module']==entry[0]);frames={};parts=[]
    for o in image['objects']:
        for name,fn in sorted(o['functions'].items()):
            e=Actions(target);low=emit.Lower(e,l,lay);env={};a,b,c,d,t,u,v,w=e.reg
            for i,(n,_) in enumerate(fn['params']):e.mem(False,b,a,i*8);env[n]=low.save(r=1)
            low.expr(fn['body'],env);frame=emit.align(low.slots*8,16);n=emit.sym(o['module'],name);frames[n]=frame;emit.need(frame<=emit.MAX_STACK,'FRAME')
            ep=Actions(target);ep.label(n);ep.mem(False,t,ep.g,8);ep.const(u,l['call_depth']);ep.branch('uge',t,u,emit.stop('CALL_DEPTH'));ep.imm(t,t,1);ep.mem(True,t,ep.g,8);ep.stack_adjust(-frame);ep.mem(True,ep.lr,ep.sp,0);parts.append((ep,e,frame,n))
    stack=emit.align(max(frames.values())*l['call_depth']+4096,16);emit.need(stack<=emit.MAX_STACK,'STACK_ENVELOPE');root=Actions(target);emit.runtime(root,l,lay,entry,ret,stack)
    for ep,e,frame,n in parts:
        root.merge(ep,n+'_p');root.merge(e,n+'_b');t=root.reg[4];root.mem(False,t,root.g,8);root.imm(t,t,-1);root.mem(True,t,root.g,8);root.mem(False,root.lr,root.sp,0);root.stack_adjust(frame);root.ret()
    return packet(emit.TARGETS[target][1],root.finish(),lay['stack']+stack)

def signed(v):return v if v<1<<63 else v-(1<<64)

def reference(raw):
    """Reference expander via the historical target encoder. No use of native output."""
    if len(raw)>MAX_INPUT:return {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}
    try:
        emit.need(len(raw)>=24 and raw[:8]==MAGIC,'HEADER');m,n,data,z=struct.unpack_from('<4I',raw,8);emit.need(m in (183,243) and 0<n and 0<data<67108864 and z==0 and len(raw)==24+12*n,'HEADER_FIELDS')
        e=emit.Machine('aarch64' if m==183 else 'riscv64')
        for i,(k,d,s,t,v) in enumerate(struct.iter_unpack('<BBBBQ',raw[24:])):
            emit.need(1<=k<=16 and max(d,s,t)<=31,'OP_OR_REG');e.label('a'+str(i));unused=lambda *xs:emit.need(not any(xs),'RESERVED')
            if k==1:unused(s,t);e.const(d,v)
            elif k==2:unused(t);emit.need(-2048<=signed(v)<=2047,'IMM');e.imm(d,s,signed(v))
            elif k==3:emit.need(v<8,'BIN');e.bin(OPS[v],d,s,t)
            elif k in (4,5,6,7):
                unused(t);emit.need(v%8==0 and v<=4194304 and (k>=6 or v<=2040),'SLOT')
                if k>=6 and v>2040:emit.need(d not in (e.scratch,e.jtmp) and s not in (e.scratch,e.jtmp),'SLOT_SCRATCH')
                (e.mem if k<6 else e.slot)(k in (5,7),d,s,v)
            elif k==8:
                unused(t);emit.need(v<67108864 and (v<=2047 or d!=e.scratch and s!=e.scratch),'ADDRESS');e.address(d,s,v)
            elif k==9:unused(d,s,t);emit.need(signed(v)!=0 and abs(signed(v))<=4194304 and v%16==0,'STACK');e.stack_adjust(signed(v))
            elif k in (10,11):unused(t,v);e.byte(k==11,d,s)
            elif k==12:emit.need(d<4 and v<n,'BRANCH');e.branch(CONDS[d],s,t,'a'+str(v))
            elif k in (13,14):unused(d,s,t);emit.need(v<n,'TRANSFER');(e.jump if k==13 else e.call)('a'+str(v))
            elif k==15:unused(d,s,t);emit.need(v in (63,64,93),'SYSCALL');e.syscall(v)
            else:unused(d,s,t,v);e.ret()
            emit.need(len(e.words)<=MAX_WORDS,'WORD_LIMIT')
        reloc=sorted((i,e.labels[n]//4) for i,k,n in e.fix);r=plan.packet(m,e.words,reloc,data);return {'status':'COMPUTED','output_hex':r.hex()}
    except (ValueError,KeyError,struct.error):return REFUSED.copy()

def controls():
    # Wire controls are data, never executed as programs.
    d=4096; arm=lambda rows:packet(183,rows,d);rv=lambda rows:packet(243,rows,d)
    r=(16,0,0,0,0); simple=arm([(1,0,0,0,0x123456789abcdef0),(12,0,0,1,2),r]);
    return {'arm-constant-branch':simple,'rv-constant-branch':rv([(1,10,0,0,MASK),(12,2,10,11,0),r]),'arm-large-slots':arm([(6,0,31,0,4096),(7,1,31,0,2040),(9,0,0,0,(-4096)&MASK),r]),'rv-large-slots':rv([(6,10,2,0,4096),(7,11,2,0,2040),(9,0,0,0,4096),r]),'arm-bins':arm([(3,0,1,2,i) for i in range(8)]+[r]),'rv-bins':rv([(3,10,11,12,i) for i in range(8)]+[r]),'empty':b'','short':simple[:23],'bad-magic':b'X'+simple[1:],'trailing':simple+b'\0','bad-op':arm([(17,0,0,0,0)]),'reg-range':arm([(1,32,0,0,0)]),'reserved':arm([(1,0,1,0,0)]),'branch-range':arm([(12,0,0,0,1)]),'imm-range':rv([(2,0,0,0,2048)]),'bad-stack':rv([(9,0,0,0,17)]),'bad-slot':arm([(6,0,31,0,7)]),'bad-syscall':rv([(15,0,0,0,0)]),'input-limit':bytes(MAX_INPUT+1)}
