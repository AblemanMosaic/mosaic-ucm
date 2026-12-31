"""Direct uncompressed RISC-V lowering: pure u32 graphs, register-only leaf ABI.
No invocation of compiler, assembler, linker, or simulator in emission.
"""
import struct
from . import ROOT
PROFILES={
 'rv32i_ilp32':(32,False,'rv32i','ilp32'),
 'rv64i_lp64':(64,False,'rv64i','lp64'),
 'rv32im_ilp32':(32,True,'rv32im','ilp32'),
 'rv64im_zbb_lp64':(64,True,'rv64im_zbb','lp64'),
}
R={'add':(0,0),'sub':(0,32),'sll':(1,0),'srl':(5,0),'xor':(4,0),'or':(6,0),'and':(7,0),'mul':(0,1),'divu':(5,1),'remu':(7,1)}
I={'addi':0,'xori':4,'andi':7,'slli':1,'srli':5}
B={'beq':0,'bne':1,'bltu':6,'bgeu':7}
MASK=0xffffffff
class Held(ValueError):pass

def require(p,msg):
    if not p:raise ValueError(msg)

def word(op,args,xlen):
    if op in R:
        d,a,b=args;f,h=R[op];return (h<<25)|(b<<20)|(a<<15)|(f<<12)|(d<<7)|0x33
    if op in I or op=='jalr':
        d,a,k=args;f=I.get(op,0)
        require((0<=k<xlen) if op in ('slli','srli') else -2048<=k<2048,'I_IMMEDIATE')
        return ((k&4095)<<20)|(a<<15)|(f<<12)|(d<<7)|(0x67 if op=='jalr' else 0x13)
    if op=='lui':
        d,k=args;require(0<=k<2**20,'U_IMMEDIATE');return (k<<12)|(d<<7)|0x37
    if op in B:
        a,b,k=args;require(k%4==0 and -4096<=k<=4094,'BRANCH_RANGE');k&=8191
        return ((k>>12)<<31)|(((k>>5)&63)<<25)|(b<<20)|(a<<15)|(B[op]<<12)|(((k>>1)&15)<<8)|(((k>>11)&1)<<7)|0x63
    raise ValueError('UNKNOWN_INSTRUCTION')

class Emitter:
    def __init__(self,profile):
        self.xlen,self.m,_,_=PROFILES[profile];self.ops=[];self.labels={};self.seq=0;self.guards=set()
    def emit(self,op,*args):self.ops.append((op,args))
    def label(self,name):require(name not in self.labels,'LABEL_DUP');self.labels[name]=len(self.ops)*4
    def fresh(self):self.seq+=1;return 'local_'+str(self.seq)
    def copy(self,d,a):
        if d!=a:self.emit('addi',d,a,0)
    def zero32(self,d):
        if self.xlen==64:self.emit('slli',d,d,32);self.emit('srli',d,d,32)
    def const(self,d,v):
        signed=v if v<2**31 else v-2**32
        if -2048<=signed<2048:self.emit('addi',d,0,signed)
        else:
            hi=(signed+2048)>>12;lo=signed-(hi<<12);self.emit('lui',d,hi&0xfffff)
            if lo:self.emit('addi',d,d,lo)
        # LUI sign extends, and a rounded high immediate can wrap at bit 31.
        self.zero32(d) if self.xlen==64 and not 0<=v<2048 else None
    def guard(self,op,b):
        if op in ('shl','lshr'):
            self.emit('addi',31,0,32);self.emit('bgeu',b,31,'shift_range');self.guards.add('shift_range')
        elif op in ('udiv','urem'):
            self.emit('beq',b,0,'division_by_zero');self.guards.add('division_by_zero')
    def mulsoft(self,d,a,b):
        # x5 multiplicand, x6 multiplier, x7 accumulator, x28 bit, x29 counter.
        self.copy(5,a);self.copy(6,b);self.emit('addi',7,0,0);self.emit('addi',29,0,32)
        loop,skip=self.fresh(),self.fresh();self.label(loop);self.emit('andi',28,6,1);self.emit('beq',28,0,skip);self.emit('add',7,7,5);self.label(skip);self.emit('slli',5,5,1);self.emit('srli',6,6,1);self.emit('addi',29,29,-1);self.emit('bne',29,0,loop);self.copy(d,7);self.zero32(d)
    def divsoft(self,d,a,b,rem):
        # 32-step restoring division. On RV32 preserve the high carry of r*2;
        # on RV64 the same carry branch is valid since we trim r to u32.
        self.copy(5,a);self.emit('addi',6,0,0);self.emit('addi',7,0,0);self.emit('addi',28,0,32)
        loop,take,skip=self.fresh(),self.fresh(),self.fresh();self.label(loop)
        self.emit('srli',29,7,31);self.emit('srli',30,5,31);self.emit('slli',5,5,1);self.zero32(5)
        self.emit('slli',7,7,1);self.emit('or',7,7,30);self.zero32(7)
        self.emit('slli',6,6,1);self.emit('bne',29,0,take);self.emit('bltu',7,b,skip);self.label(take)
        self.emit('sub',7,7,b);self.zero32(7);self.emit('addi',6,6,1);self.label(skip)
        self.emit('addi',28,28,-1);self.emit('bne',28,0,loop);self.copy(d,7 if rem else 6);self.zero32(d)
    def ret(self):self.emit('jalr',0,1,0)
    def finish(self):
        for label,low in [('shift_range',-1),('division_by_zero',-2)]:
            if label in self.guards:
                self.label(label);self.emit('addi',10,0,low)
                if self.xlen==32:self.emit('addi',11,0,-1)
                self.ret()
        require(len(self.ops)<=1024,'STATIC_INSTRUCTION_BUDGET')
        decoded=[];raw=bytearray()
        for i,(op,args) in enumerate(self.ops):
            pc=4*i
            if op in B:args=(*args[:2],self.labels[args[2]]-pc)
            raw.extend(struct.pack('<I',word(op,args,self.xlen)));decoded.append({'offset':pc,'op':op,'args':list(args)})
        return bytes(raw),decoded

def lower(graph,profile):
    from mcct_d.hlir import check_profile
    check_profile('direct_entry',graph);require(profile in PROFILES,'TARGET_PROFILE');e=Emitter(profile)
    nodes=graph['nodes'];last={n['id']:i for i,n in enumerate(nodes)}
    for i,n in enumerate(nodes):
        for a in n.get('args',[]):last[a]=i
    last[graph['output']]=len(nodes)
    # x10..17 are caller-save value registers; x5..7,x28..31 exclusively scratch.
    regs={};alloc=[];free=set(range(10,18));known={n['id']:n['value'] for n in nodes if n['op']=='const'}
    for i,n in enumerate(nodes):
        ident=n['id'];op=n['op'];args=n.get('args',[])
        if op=='input':
            d=10+graph['inputs'].index(n['name']);require(d in free,'INPUT_ALLOC');free.remove(d);e.zero32(d)
        else:
            a=[regs[k] for k in args];reusable=[k for k in dict.fromkeys(args) if last[k]==i]
            # Software loops retain both operands; reuse only after their internal scratch work.
            if reusable:d=regs[reusable[0]]
            elif free:d=min(free);free.remove(d)
            else:raise Held('REGISTER_PRESSURE_NO_SPILL')
            if op=='const':e.const(d,n['value'])
            elif op=='not':e.emit('xori',d,a[0],-1);e.zero32(d)
            elif op in ('shl','lshr'):
                # Constant in-range shift doesn't require a dynamic guard.
                if args[1] in known and known[args[1]]<32:e.emit('slli' if op=='shl' else 'srli',d,a[0],known[args[1]])
                else:e.guard(op,a[1]);e.emit('sll' if op=='shl' else 'srl',d,*a)
                if op=='shl':e.zero32(d)
            elif op=='mul':
                if e.m:e.emit('mul',d,*a);e.zero32(d)
                else:e.mulsoft(d,*a)
            elif op in ('udiv','urem'):
                if args[1] not in known or known[args[1]]==0:e.guard(op,a[1])
                if e.m:e.emit('divu' if op=='udiv' else 'remu',d,*a)
                else:e.divsoft(d,*a,op=='urem')
            else:
                require(op in ('add','sub','and','or','xor'),'OP_PROFILE');e.emit(op,d,*a)
                if op in ('add','sub'):e.zero32(d)
            for k in reusable:
                r=regs.pop(k)
                if r!=d:free.add(r)
        regs[ident]=d;alloc.append({'node':ident,'register':d,'end_node_index':last[ident]})
        if last[ident]==i:free.add(d);del regs[ident]
    e.copy(10,regs[graph['output']]);
    if e.xlen==32:e.emit('addi',11,0,0)
    e.ret();raw,plan=e.finish()
    return raw,plan,alloc
