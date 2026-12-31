"""Direct AArch64/RV64IM pure scalar function emission. No external tools.
Source semantics are checked by the independent HLIR oracle. Local target profile.
"""
import struct
from mcct_general2 import source_oracle as oracle
from mcct_lift5 import lift

TARGETS={'aarch64':('aarch64-linux-gnu',183,()),'riscv64':('riscv64-linux-gnu',243,('-march=rv64im','-mabi=lp64','-mno-relax'))}
class Hold(ValueError): pass

def need(ok,msg):
    if not ok: raise Hold(msg)

def align(x,a): return (x+a-1)//a*a

def elf(code,machine):
    """ELF64 ET_REL, one defined function, no relocations/imports."""
    names=b'\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0'
    strings=b'\0mcct_eval\0'; sym=bytes(24)+struct.pack('<IBBHQQ',1,0x12,0,1,0,len(code))
    out=bytearray(64); sections=[(0,)*10]
    def sec(name,typ,flags,data,al,link=0,info=0,ent=0):
        out.extend(bytes(-len(out)%al)); off=len(out);out.extend(data)
        sections.append((names.index(name.encode()+b'\0'),typ,flags,0,off,len(data),link,info,al,ent))
    sec('.text',1,6,code,4);sec('.symtab',2,0,sym,8,3,1,24);sec('.strtab',3,0,strings,1);sec('.shstrtab',3,0,names,1);sec('.note.GNU-stack',1,0,b'',1)
    out.extend(bytes(-len(out)%8));off=len(out)
    for s in sections:out.extend(struct.pack('<IIQQQQIIQQ',*s))
    out[:64]=b'\x7fELF\x02\x01\x01'+bytes(9)+struct.pack('<HHIQQQIHHHHHH',1,machine,1,0,0,off,0,64,0,0,64,len(sections),4)
    return bytes(out)

class Encoder:
    def __init__(self,target):
        need(target in TARGETS,'TARGET');self.target=target;self.arm=target=='aarch64';self.words=[];self.lines=[];self.labels={};self.fix=[];self.serial=0
        self.arg,self.count,self.out,self.acc,self.left,self.tmp,self.sp=(0,1,2,3,4,5,31) if self.arm else (10,11,12,5,6,7,2)
        self.zero=31 if self.arm else 0
    def r(self,n):return ('xzr' if n==31 else 'x'+str(n)) if self.arm else 'x'+str(n)
    def put(self,w,line): self.words.append(w);self.lines.append(line)
    def label(self,n):need(n not in self.labels,'DUPLICATE_LABEL');self.labels[n]=len(self.words)*4;self.lines.append(n+':')
    def new(self):self.serial+=1;return '.Lmcct'+str(self.serial)
    def rv_i(self,opc,d,f,s,k):return ((k&4095)<<20)|(s<<15)|(f<<12)|(d<<7)|opc
    def rv_r(self,d,s,t,f,f7=0):return (f7<<25)|(t<<20)|(s<<15)|(f<<12)|(d<<7)|0x33
    def imm(self,d,s,k):
        if self.arm:
            name='sub' if k<0 else 'add';b=0xd1000000 if k<0 else 0x91000000
            self.put(b|(abs(k)<<10)|(s<<5)|d,f'{name} '+('sp' if d==31 else self.r(d))+', '+('sp' if s==31 else self.r(s))+f', #{abs(k)}')
        else:self.put(self.rv_i(0x13,d,0,s,k),f'addi {self.r(d)}, {self.r(s)}, {k}')
    def const(self,d,n):
        need(0<=n<2**64,'CONSTANT')
        if self.arm:
            for i in range(4):
                v=n>>(i*16)&65535
                if i==0 or v:self.put((0xd2800000 if i==0 else 0xf2800000)|(i<<21)|(v<<5)|d,f'{"movz" if i==0 else "movk"} {self.r(d)}, #{v}, lsl #{16*i}')
        else:
            bs=n.to_bytes(8,'big').lstrip(b'\0') or b'\0';self.imm(d,0,bs[0])
            for b in bs[1:]:
                self.put(self.rv_i(0x13,d,1,d,8),f'slli {self.r(d)}, {self.r(d)}, 8')
                if b:self.imm(d,d,b)
    def mem(self,write,d,s,k):
        need(0<=k<=2040 and k%8==0,'SLOT_OFFSET');r='sp' if s==self.sp and self.arm else self.r(s)
        if self.arm:self.put((0xf9000000 if write else 0xf9400000)|((k//8)<<10)|(s<<5)|d,f'{"str" if write else "ldr"} {self.r(d)}, [{r}, #{k}]')
        elif write:self.put(((k>>5)<<25)|(d<<20)|(s<<15)|(3<<12)|((k&31)<<7)|0x23,f'sd {self.r(d)}, {k}({r})')
        else:self.put(self.rv_i(3,d,3,s,k),f'ld {self.r(d)}, {k}({r})')
    def bin(self,op,d,s,t):
        if self.arm:
            base={'add':0x8b000000,'sub':0xcb000000,'mul':0x9b007c00,'band':0x8a000000,'bor':0xaa000000,'bxor':0xca000000,'shl':0x9ac02000,'lshr':0x9ac02400}[op]
            a={'band':'and','bor':'orr','bxor':'eor','shl':'lslv','lshr':'lsrv'}.get(op,op)
            self.put(base|(t<<16)|(s<<5)|d,f'{a} {self.r(d)}, {self.r(s)}, {self.r(t)}')
        else:
            f,f7={'add':(0,0),'sub':(0,32),'mul':(0,1),'band':(7,0),'bor':(6,0),'bxor':(4,0),'shl':(1,0),'lshr':(5,0)}[op]
            a={'band':'and','bor':'or','bxor':'xor','shl':'sll','lshr':'srl'}.get(op,op)
            self.put(self.rv_r(d,s,t,f,f7),f'{a} {self.r(d)}, {self.r(s)}, {self.r(t)}')
    def jump(self,n):
        self.fix.append((len(self.words),'jump',n));self.put(0x14000000 if self.arm else 0x6f,('b ' if self.arm else 'jal x0, ')+n)
    def branch(self,op,s,t,n):
        if self.arm:
            self.put(0xeb00001f|(t<<16)|(s<<5),f'cmp {self.r(s)}, {self.r(t)}')
            cond={'eq':0,'ne':1,'uge':2,'ult':3}[op];self.fix.append((len(self.words),'cond',n));self.put(0x54000000|cond,f'b.{ {"eq":"eq","ne":"ne","uge":"hs","ult":"lo"}[op]} {n}')
        else:
            # Invert the branch and skip one JAL; no 12-bit distant branch dependency.
            inv={'eq':('bne',1),'ne':('beq',0),'uge':('bltu',6),'ult':('bgeu',7)}[op];skip=self.new()
            self.put((t<<20)|(s<<15)|(inv[1]<<12)|(4<<8)|0x63,f'{inv[0]} {self.r(s)}, {self.r(t)}, {skip}');self.jump(n);self.label(skip)
    def ret(self):self.put(0xd65f03c0 if self.arm else 0x8067,'ret' if self.arm else 'jalr x0, 0(x1)')
    def finish(self):
        for i,kind,n in self.fix:
            off=self.labels[n]-i*4;need(off%4==0,'BRANCH_ALIGN')
            if self.arm:
                bits=26 if kind=='jump' else 19;need(-(1<<(bits-1))<=off//4<(1<<(bits-1)),'BRANCH_RANGE');self.words[i]|=(off//4&((1<<bits)-1))<<(0 if kind=='jump' else 5)
            else:
                need(kind=='jump' and -(1<<20)<=off<1<<20,'JAL_RANGE');u=off&0x1fffff
                self.words[i]|=((u>>20)&1)<<31|((u>>1)&0x3ff)<<21|((u>>11)&1)<<20|((u>>12)&0xff)<<12
        code=b''.join(struct.pack('<I',w) for w in self.words);need(0<len(code)<65536,'CODE_LIMIT')
        asm='.text\n'+('' if self.arm else '.option norvc\n.option norelax\n')+'.globl mcct_eval\n.type mcct_eval, %function\n.p2align 2\nmcct_eval:\n'+'\n'.join(self.lines)+'\n.size mcct_eval, .-mcct_eval\n.section .note.GNU-stack,"",%progbits\n'
        return code,asm.encode('ascii')

class Lower:
    def __init__(self,encoder,mods,limits,root):self.e=encoder;self.mods=mods;self.root=root;self.limits=limits;self.slots=0;self.nodes=0
    def slot(self): n=self.slots*8;self.slots+=1;need(self.slots<=254,'STACK_SLOT_LIMIT');return n
    def save(self,n):self.e.mem(True,self.e.acc,self.e.sp,n)
    def get(self,n,d=None):self.e.mem(False,self.e.acc if d is None else d,self.e.sp,n)
    def expr(self,x,env,active):
        self.nodes+=1;need(self.nodes<=8192 and len(active)<=min(8,self.limits['call_depth']),'EXPANSION_LIMIT')
        e=self.e;a=e.acc;l=e.left;t=e.tmp;z=e.zero
        if isinstance(x,str):
            if x in ('true','false'):e.const(a,int(x=='true'))
            else:need(x in env,'UNBOUND');self.get(env[x])
            return
        op,*v=x
        if op=='u64':e.const(a,int(v[0]));return
        if op=='let':self.expr(v[1],env,active);n=self.slot();self.save(n);self.expr(v[2],{**env,v[0]:n},active);return
        if op=='call':
            m,f,*xs=v;key=(m,f);fn=self.mods[m].funcs[f];need(key not in active and all(k in ('u64','bool') for _,k in fn.args) and fn.returns in ('u64','bool'),'CALL_OUTSIDE_PROFILE')
            # The legacy wrapper declares module-level input; only the checked pure closure is lowered.
            need(self.mods[m].effect=='none' or m==self.root[0],'EFFECT_OUTSIDE_PROFILE');env2={}
            for (name,_),value in zip(fn.args,xs):self.expr(value,env,active);n=self.slot();self.save(n);env2[name]=n
            self.expr(fn.body,env2,(*active,key));return
        if op in ('if','and','or'):
            other,end=e.new(),e.new();self.expr(v[0],env,active);e.branch('ne' if op=='or' else 'eq',a,z,other);self.expr(v[1],env,active);e.jump(end);e.label(other)
            if op=='if':self.expr(v[2],env,active)
            else:e.const(a,int(op=='or'))
            e.label(end);return
        if op=='require':self.expr(v[0],env,active);e.branch('eq',a,z,'.Lrequire');self.expr(v[1],env,active);return
        if op=='not':self.expr(v[0],env,active);e.const(t,1);e.bin('bxor',a,a,t);return
        need(op in ('add','sub','mul','band','bor','bxor','shl','lshr','lt','eq'),'EXPRESSION_OUTSIDE_PROFILE:'+op)
        self.expr(v[0],env,active);n=self.slot();self.save(n);self.expr(v[1],env,active);self.get(n,l)
        if op in ('eq','lt'):
            yes,end=e.new(),e.new();e.branch('eq' if op=='eq' else 'ult',l,a,yes);e.const(a,0);e.jump(end);e.label(yes);e.const(a,1);e.label(end);return
        if op in ('shl','lshr'):e.const(t,64);e.branch('uge',a,t,'.Lshift')
        e.bin(op,a,l,a)

def lower(sources,config,kernel,arity,target):
    need(type(arity) is int and 0<=arity<=4,'ARITY');need(config==lift.config(arity),'FIXED_PURE_KERNEL_CONFIG');mods,_,limits=oracle.check_sources(sources,config);kernel=tuple(kernel);fn=mods[kernel[0]].funcs[kernel[1]];need(fn.returns=='u64' and len(fn.args)==arity and all(t=='u64' for _,t in fn.args),'KERNEL_SIGNATURE')
    e=Encoder(target);c=Lower(e,mods,limits,kernel);env={}
    # Reserve one frame instruction; patch it after static slot assignment.
    e.imm(e.sp,e.sp,0);e.const(e.tmp,arity);e.branch('ne',e.count,e.tmp,'.Larity');e.branch('eq',e.out,e.zero,'.Lnull')
    if arity:e.branch('eq',e.arg,e.zero,'.Lnull')
    for i,(n,_) in enumerate(fn.args):
        slot=c.slot();e.mem(False,e.acc,e.arg,i*8);c.save(slot);env[n]=slot
    c.expr(fn.body,env,(kernel,));need(c.nodes+arity*100+100<=limits['fuel'],'STATIC_FUEL_ENVELOPE');e.mem(True,e.acc,e.out,0);e.const(e.arg,0);e.jump('.Lend')
    for name,status in [('shift',1),('arity',2),('null',3),('require',4)]:e.label('.L'+name);e.const(e.arg,status);e.jump('.Lend')
    e.label('.Lend');frame=align(max(c.slots*8,1),16);need(frame<=2032,'STACK_FRAME_LIMIT');e.imm(e.sp,e.sp,frame);e.ret()
    tmp=Encoder(target);tmp.imm(e.sp,e.sp,-frame);e.words[0]=tmp.words[0];e.lines[0]=tmp.lines[0]
    code,asm=e.finish();return {'kernel.text':code,'kernel.s':asm,'kernel.o':elf(code,TARGETS[target][1])},{'target':target,'arity':arity,'stack_bytes':frame,'stack_slots':c.slots,'expanded_nodes':c.nodes,'code_bytes':len(code),'kernel':list(kernel)}

def build(raw,target):
    hl,a=lift.lift(raw);art,meta=lower([hl],lift.config(a),('lifted','fkernel'),a,target);return {'lifted.hlir':hl,**art},meta
