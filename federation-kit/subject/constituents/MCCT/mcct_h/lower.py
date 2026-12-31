"""Local H revision. Same pure-u32 semantics and ISA subset as G. No external tool calls.
All nodes still evaluated in graph order; only constants can be elided as operands.
"""
from mcct_g.lower import Emitter,PROFILES,lower as baseline,Held,require,MASK
VARIANTS=('BASELINE','COMPACT','FAST')

def power(v):return v.bit_length()-1 if v and v&(v-1)==0 else None
def signed(v):return v if v<2**31 else v-2**32
def fits(v):return -2048<=v<=2047

# A local instruction pattern, with immediate and its operand side. Only the
# listed constant occurrence may be omitted. Evaluation of nonconstants stays ordered.
def pattern(n,known):
    op=n['op'];a=n.get('args',[])
    if len(a)!=2:return None
    for j in ([1,0] if op in ('add','and','xor','mul') else [1]):
        if a[j] not in known:continue
        v=known[a[j]];k=power(v)
        if op in ('shl','lshr') and v<32:return ('shift',j,v)
        if op=='add' and fits(signed(v)):return ('addimm',j,signed(v))
        if op=='sub' and fits(-signed(v)):return ('addimm',j,-signed(v))
        if op in ('and','xor') and v<2048:return (op+'imm',j,v)
        if op=='mul' and k is not None:return ('mulshift',j,k)
        if op in ('udiv','urem') and k is not None:return (op+'pow',j,k)
    return None

class OptimizedEmitter(Emitter):
    def __init__(self,profile,variant):super().__init__(profile);self.variant=variant
    def const(self,d,v):
        s=signed(v)
        if fits(s):self.emit('addi',d,0,s);wide=s<0
        else:
            hi=(s+2048)>>12;lo=s-(hi<<12);self.emit('lui',d,hi&0xfffff)
            if lo:self.emit('addi',d,d,lo)
            # Rounded high at 0x80000 sign-extends, even when v is positive.
            wide=not 0<=hi<2**19
        if wide:self.zero32(d)
    def mulsoft(self,d,a,b):
        self.copy(5,a);self.copy(6,b)
        if self.variant=='FAST':
            # Choose the shorter unsigned multiplier (zero-extended inputs).
            skip=self.fresh();self.emit('bgeu',5,6,skip);self.copy(28,5);self.copy(5,6);self.copy(6,28);self.label(skip)
        self.emit('addi',7,0,0);loop,skip=self.fresh(),self.fresh();self.label(loop)
        self.emit('andi',28,6,1);self.emit('beq',28,0,skip);self.emit('add',7,7,5);self.label(skip)
        self.emit('slli',5,5,1);self.emit('srli',6,6,1);self.emit('bne',6,0,loop);self.copy(d,7);self.zero32(d)
    def divsoft(self,d,a,b,rem):
        # FAST adds a data-dependent shortcut for a < b. Guard for b == 0
        # already emitted by caller. End is a genuine in-function label.
        if self.variant=='FAST':
            normal,end=self.fresh(),self.fresh();self.emit('bgeu',a,b,normal)
            if rem:self.copy(d,a)
            else:self.emit('addi',d,0,0)
            self.emit('beq',0,0,end);self.label(normal)
        if self.xlen==32:super().divsoft(d,a,b,rem)
        else:
            # RV64: a 33-bit intermediate remainder cannot overflow XLEN.
            # Align dividend to bit 63 and shift without re-normalizing it.
            self.emit('slli',5,a,32);self.emit('addi',6,0,0);self.emit('addi',7,0,0);self.emit('addi',28,0,32)
            loop,skip=self.fresh(),self.fresh();self.label(loop)
            self.emit('srli',30,5,63);self.emit('slli',5,5,1);self.emit('slli',7,7,1);self.emit('or',7,7,30)
            self.emit('slli',6,6,1);self.emit('bltu',7,b,skip);self.emit('sub',7,7,b);self.emit('addi',6,6,1);self.label(skip)
            self.emit('addi',28,28,-1);self.emit('bne',28,0,loop);self.copy(d,7 if rem else 6)
        if self.variant=='FAST':self.label(end)

def lower(g,profile,variant):
    from mcct_d.hlir import check_profile
    require(variant in VARIANTS,'VARIANT');check_profile('h_entry',g)
    if variant=='BASELINE':return baseline(g,profile)
    e=OptimizedEmitter(profile,variant);nodes=g['nodes'];known={n['id']:n['value'] for n in nodes if n['op']=='const'}
    patterns={n['id']:pattern(n,known) for n in nodes};used={n['id']:[] for n in nodes}
    for i,n in enumerate(nodes):
        pat=patterns[n['id']]
        for j,a in enumerate(n.get('args',[])):
            if not pat or j!=pat[1]:used[a].append(i)
    used[g['output']].append(len(nodes));last={k:max(v) for k,v in used.items() if v}
    # Bounds are conservative unsigned maxima; normalized invariant at every node.
    bounds={};regs={};free=set(range(10,18));alloc=[]
    for i,n in enumerate(nodes):
        ident=n['id'];op=n['op'];args=n.get('args',[]);pat=patterns[ident]
        if ident not in last:
            require(op in ('input','const'),'NONTRIVIAL_ELISION');alloc.append({'node':ident,'strategy':'UNUSED_OR_IMMEDIATE_ONLY'});continue
        if op=='input':
            d=10+g['inputs'].index(n['name']);require(d in free,'INPUT_ALLOC');free.remove(d);e.zero32(d);bound=MASK
        else:
            actual=[a for j,a in enumerate(args) if not pat or j!=pat[1]];a=[regs[k] for k in actual];b=[bounds[k] for k in actual];reuse=[k for k in dict.fromkeys(actual) if last[k]==i]
            if ident==g['output'] and 10 in free:d=10;free.remove(d)
            elif reuse:d=regs[reuse[0]]
            elif free:d=min(free);free.remove(d)
            else:raise Held('REGISTER_PRESSURE_NO_SPILL')
            bound=MASK;trim=False
            if op=='const':e.const(d,n['value']);bound=n['value']
            elif pat:
                kind,j,k=pat
                if kind=='shift':
                    e.emit('slli' if op=='shl' else 'srli',d,a[0],k)
                    if op=='shl':trim=(b[0]<<k)>MASK;bound=min(MASK,b[0]<<k)
                    else:bound=b[0]>>k
                elif kind=='addimm':
                    e.emit('addi',d,a[0],k);trim=k<0 or b[0]+k>MASK;bound=MASK if trim else b[0]+k
                elif kind in ('andimm','xorimm'):
                    e.emit('andi' if kind=='andimm' else 'xori',d,a[0],k);bound=min(b[0],k) if kind=='andimm' else MASK
                elif kind=='mulshift':
                    e.emit('slli',d,a[0],k);trim=(b[0]<<k)>MASK;bound=min(MASK,b[0]<<k)
                elif kind=='udivpow':e.emit('srli',d,a[0],k);bound=b[0]>>k
                elif kind=='urempow':
                    bound=(1<<k)-1
                    if k<=11:e.emit('andi',d,a[0],bound)
                    else:e.emit('slli',d,a[0],e.xlen-k);e.emit('srli',d,d,e.xlen-k)
                else:raise ValueError('PATTERN')
            elif op=='not':e.emit('xori',d,a[0],-1);trim=True
            elif op in ('shl','lshr'):
                e.guard(op,a[1]);e.emit('sll' if op=='shl' else 'srl',d,*a);trim=op=='shl';bound=b[0] if op=='lshr' else MASK
            elif op=='mul':
                if e.m:e.emit('mul',d,*a);trim=b[0]*b[1]>MASK;bound=min(MASK,b[0]*b[1])
                else:e.mulsoft(d,*a)
            elif op in ('udiv','urem'):
                if args[1] not in known or known[args[1]]==0:e.guard(op,a[1])
                if e.m:e.emit('divu' if op=='udiv' else 'remu',d,*a)
                else:e.divsoft(d,*a,op=='urem')
                bound=b[0] if op=='udiv' else min(b)
            else:
                require(op in ('add','sub','and','or','xor'),'OP_PROFILE');e.emit(op,d,*a)
                if op=='add':trim=b[0]+b[1]>MASK;bound=min(MASK,b[0]+b[1])
                elif op=='sub':trim=True
                elif op=='and':bound=min(b)
            if trim:e.zero32(d)
            for k in reuse:
                r=regs.pop(k)
                if r!=d:free.add(r)
        regs[ident]=d;bounds[ident]=bound;alloc.append({'node':ident,'register':d,'last_use':last[ident],'upper_bound':bound,'pattern':pat})
    e.copy(10,regs[g['output']]);
    if e.xlen==32:e.emit('addi',11,0,0)
    e.ret();raw,plan=e.finish();return raw,plan,alloc
