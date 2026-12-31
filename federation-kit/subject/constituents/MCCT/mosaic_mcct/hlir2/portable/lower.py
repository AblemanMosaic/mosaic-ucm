"""Direct x86-64 and AArch64 encoding from the inherited RV64-shaped local plan.
No compiler, assembler or linker is invoked. The shared plan is a local
execution contract, not admitted CEIR. Only the explicitly mapped subset is supported.
"""
import struct
from mcct.model import need,root
from mcct_common import digest
from ..native.lower import compile_hlir2

TARGETS={'x86_64_sysv':62,'aarch64_aapcs64':183}

def elf(code,machine):
    # ET_REL with one global function and no relocations or imports.
    names=b'\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0'; st=b'\0mcct_entry\0';sy=bytes(24)+struct.pack('<IBBHQQ',1,0x12,0,1,0,len(code))
    out=bytearray(64);sections=[(0,)*10]
    def sec(name,kind,flags,b,al,link=0,info=0,ent=0):
        out.extend(bytes(-len(out)%al));off=len(out);out.extend(b);sections.append((names.index(name.encode()+b'\0'),kind,flags,0,off,len(b),link,info,al,ent))
    sec('.text',1,6,code,16 if machine==62 else 4);sec('.symtab',2,0,sy,8,3,1,24);sec('.strtab',3,0,st,1);sec('.shstrtab',3,0,names,1);sec('.note.GNU-stack',1,0,b'',1)
    out.extend(bytes(-len(out)%8));off=len(out)
    for s in sections:out.extend(struct.pack('<IIQQQQIIQQ',*s))
    out[:64]=b'\x7fELF\x02\x01\x01'+bytes(9)+struct.pack('<HHIQQQIHHHHHH',1,machine,1,0,0,off,0,64,0,0,64,len(sections),4)
    return bytes(out)

class X86:
    # RV a0/a1/a2/a3 -> SysV rdi/rsi/r11/rcx; r12 holds zero, saved.
    reg={0:12,2:4,10:7,11:6,12:11,13:1,14:8,15:9,16:10}
    def __init__(self):self.b=bytearray();self.fix=[];self.labels={};self.b.extend(b'\x41\x54\x45\x31\xe4');self.mov(11,2);self.rr(0x89,6,6,False);self.rr(0x89,1,1,False)
    def raw(self,*v):self.b.extend(v)
    def rex(self,w,r=0,b=0):
        v=0x40|(8 if w else 0)|((r>>3)<<2)|(b>>3)
        if v!=0x40:self.raw(v)
    def rr(self,op,d,s,w=True):self.rex(w,s,d);self.raw(op,0xc0|((s&7)<<3)|(d&7))
    def mov(self,d,s):
        if d!=s:self.rr(0x89,d,s)
    def imm(self,ext,d,v):self.rex(True,0,d);self.raw(0x81,0xc0|(ext<<3)|(d&7));self.b.extend(struct.pack('<i',v))
    def const(self,d,v):self.rex(True,0,d);self.raw(0xb8+(d&7));self.b.extend(struct.pack('<Q',v%2**64))
    def mem(self,op,r,base,k):
        self.rex(False,r,base);self.raw(op,0x80|((r&7)<<3)|(base&7));
        if base&7==4:self.raw(0x24)
        self.b.extend(struct.pack('<i',k))
    def branch(self,prefix,dest):self.b.extend(prefix);self.fix.append((len(self.b),dest));self.b.extend(bytes(4))
    def emit(self,row):
        op,a=row['op'],row['args'];pc=row['offset'];self.labels[pc]=len(self.b);R=self.reg
        if op=='jalr':need(a==[0,1,0],'RET');self.mov(0,7);self.raw(0x41,0x5c,0xc3);return
        if op=='jal':need(a[0]==0,'JAL');self.branch(b'\xe9',pc+a[1]);return
        if op in ('beq','bne','bltu','bgeu'):
            self.rr(0x39,R[a[0]],R[a[1]]);self.branch(bytes([0x0f,{'beq':0x84,'bne':0x85,'bltu':0x82,'bgeu':0x83}[op]]),pc+a[2]);return
        d=R[a[0]]
        if op in ('lwu','sw'):self.mem(0x8b if op=='lwu' else 0x89,d,R[a[1]],a[2]);return
        if op=='lui':
            v=(a[1]&0xfffff)<<12;self.const(d,v-2**32 if v>=2**31 else v);return
        s=R[a[1]]
        if op in ('addi','andi','xori'):
            self.mov(d,s);self.imm({'addi':0,'andi':4,'xori':6}[op],d,a[2]);return
        if op in ('slli','srli'):
            self.mov(d,s);self.rex(True,0,d);self.raw(0xc1,0xc0|((4 if op=='slli' else 5)<<3)|(d&7),a[2]);return
        t=R[a[2]]
        if op=='sltu':
            self.rr(0x39,s,t);self.rex(False,0,d);self.raw(0x0f,0x92,0xc0|(d&7));self.rex(True,d,d);self.raw(0x0f,0xb6,0xc0|((d&7)<<3)|(d&7));return
        if op in ('divu','remu'):
            need(t not in (0,2),'DIV_REGISTER');self.mov(0,s);self.rr(0x31,2,2,False);self.rex(True,0,t);self.raw(0xf7,0xf0|(t&7));self.mov(d,0 if op=='divu' else 2);return
        if op in ('sll','srl'):
            # RCX is dead after the initial ABI length guard in this local plan.
            need(d!=1 and s!=1,'SHIFT_REGISTER');self.mov(1,t);self.mov(d,s);self.rex(True,0,d);self.raw(0xd3,0xc0|((4 if op=='sll' else 5)<<3)|(d&7));return
        if op=='mul':
            need(d==s or d!=t,'ALIAS');self.mov(d,s);self.rex(True,d,t);self.raw(0x0f,0xaf,0xc0|((d&7)<<3)|(t&7));return
        need(op in ('add','sub','xor','or','and'),'UNSUPPORTED_PLAN_OP:'+op);need(d==s or d!=t,'ALIAS');self.mov(d,s);self.rr({'add':1,'sub':0x29,'xor':0x31,'or':9,'and':0x21}[op],d,t)
    def finish(self):
        for at,d in self.fix:struct.pack_into('<i',self.b,at,self.labels[d]-at-4)
        return bytes(self.b)

class Arm:
    # RV a0..a6 -> x0..x6, x7/x8 scratch, xzr=31, SP=31 in add-immediate/memory.
    reg={0:31,2:31,10:0,11:1,12:2,13:3,14:4,15:5,16:6}
    def __init__(self):self.w=[0x2a0103e1,0x2a0303e3];self.fix=[];self.labels={}
    def word(self,v):self.w.append(v)
    def rr(self,b,d,s,t):self.word(b|(t<<16)|(s<<5)|d)
    def const(self,d,v):
        v%=2**64;self.word(0xd2800000|((v&65535)<<5)|d)
        for i in range(1,4):
            if (v>>(16*i))&65535:self.word(0xf2800000|(i<<21)|(((v>>(16*i))&65535)<<5)|d)
    def emit(self,row):
        op,a=row['op'],row['args'];pc=row['offset'];self.labels[pc]=len(self.w);R=self.reg
        if op=='jalr':need(a==[0,1,0],'RET');self.word(0xd65f03c0);return
        if op=='jal':need(a[0]==0,'JAL');self.fix.append((len(self.w),pc+a[1],None));self.word(0);return
        if op in ('beq','bne','bltu','bgeu'):
            self.rr(0xeb000000,31,R[a[0]],R[a[1]]);self.fix.append((len(self.w),pc+a[2],{'beq':0,'bne':1,'bltu':3,'bgeu':2}[op]));self.word(0);return
        d=R[a[0]]
        if op in ('lwu','sw'):
            k=a[2];need(k%4==0 and 0<=k//4<4096,'MEM_OFFSET');self.word((0xb9400000 if op=='lwu' else 0xb9000000)|((k//4)<<10)|(R[a[1]]<<5)|d);return
        if op=='lui':
            v=(a[1]&0xfffff)<<12;self.const(d,v-2**32 if v>=2**31 else v);return
        s=R[a[1]]
        if op=='addi':
            k=a[2]
            if a[1]==0:self.const(d,k)
            else:need(abs(k)<4096,'IMM');self.word((0x91000000 if k>=0 else 0xd1000000)|(abs(k)<<10)|(s<<5)|d)
            return
        if op in ('andi','xori'):
            self.const(7,a[2]);self.rr(0x8a000000 if op=='andi' else 0xca000000,d,s,7);return
        if op in ('slli','srli'):
            k=a[2];r=(-k)%64 if op=='slli' else k;ms=63-k if op=='slli' else 63;self.word(0xd3400000|(r<<16)|(ms<<10)|(s<<5)|d);return
        t=R[a[2]]
        if op=='sltu':self.rr(0xeb000000,31,s,t);self.word(0x9a9f27e0|d);return # cset xd,lo (csinc xzr,xzr,hs)
        if op=='add' and (a[1]==2 or a[2]==2):
            # SP as base: ADD extended register with UXTX.
            other=t if a[1]==2 else s;self.word(0x8b206000|(other<<16)|(31<<5)|d);return
        if op=='remu':self.rr(0x9ac00800,7,s,t);self.word(0x9b008000|(t<<16)|(s<<10)|(7<<5)|d);return
        if op=='mul':self.word(0x9b007c00|(t<<16)|(s<<5)|d);return
        m={'add':0x8b000000,'sub':0xcb000000,'xor':0xca000000,'or':0xaa000000,'and':0x8a000000,'sll':0x9ac02000,'srl':0x9ac02400,'divu':0x9ac00800};need(op in m,'UNSUPPORTED_PLAN_OP:'+op);self.rr(m[op],d,s,t)
    def finish(self):
        for at,d,cond in self.fix:
            k=self.labels[d]-at
            if cond is None:need(-2**25<=k<2**25,'BRANCH_RANGE');self.w[at]=0x14000000|(k&0x3ffffff)
            else:need(-2**18<=k<2**18,'BRANCH_RANGE');self.w[at]=0x54000000|((k&0x7ffff)<<5)|cond
        return struct.pack('<'+'I'*len(self.w),*self.w)

def compile_portable(raw,target):
    need(target in TARGETS,'PORTABLE_TARGET');p=compile_hlir2(raw,'rv64im_zbb_lp64');a=p['abi'];plan=p['receipt']['instruction_plan'];e=X86() if target=='x86_64_sysv' else Arm()
    for r in plan:e.emit(r)
    code=e.finish();obj=elf(code,TARGETS[target]);ir={'schema':'mosaic.mcct.hlir2.portable-local.v1','semantic_root':a['ir_root'],'plan_origin':p['execution_ir'],'target':target,'offset_map':{str(k):v if target=='x86_64_sysv' else 4*v for k,v in e.labels.items()},'admission':'HELD_NOT_CANONICAL_CEIR'}
    return {'code':code,'object':obj,'abi':a,'execution_ir':ir,'receipt':{'schema':'mosaic.mcct.hlir2.portable-receipt.v1','profile':target,'ir_root':a['ir_root'],'execution_ir_root':root(ir),'plan_origin_sha256':p['receipt']['code_sha256'],'stack_bytes':p['receipt']['stack_bytes']+(8 if target=='x86_64_sysv' else 0),'code_bytes':len(code),'code_sha256':digest(code),'object_sha256':digest(obj),'standing':'INFORMATION_ONLY','authority_effect':'NONE','ceir_admission':'HELD','effects':[],'entry_abi':'SysV AMD64' if target=='x86_64_sysv' else 'AAPCS64','emission_external_tools':False}}
