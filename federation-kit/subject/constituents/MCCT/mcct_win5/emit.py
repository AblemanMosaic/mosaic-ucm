"""Direct x64 Windows pure-kernel lowering. No external assembler/compiler/linker.
Input is checked HLIR v2 from the bounded R001 lift. This is not a general Windows runtime.
"""
import struct
from mcct_general2 import source_oracle as oracle
from mcct_lift5 import lift

class Hold(ValueError): pass

def need(ok, reason):
    if not ok: raise Hold(reason)

def p16(x): return struct.pack('<H',x)
def p32(x): return struct.pack('<I',x)
def p64(x): return struct.pack('<Q',x)
def align(n,a): return (n+a-1)//a*a

class Code:
    def __init__(self, functions):
        self.b=bytearray(); self.labels={}; self.fix=[]; self.slots=0; self.functions=functions; self.serial=0; self.nodes=0
    def e(self,h): self.b.extend(bytes.fromhex(h))
    def label(self,n):
        need(n not in self.labels,'LABEL_DUP'); self.labels[n]=len(self.b)
    def new(self): self.serial+=1; return 'label'+str(self.serial)
    def jump(self,op,n):
        self.e(op); self.fix.append((len(self.b),n)); self.b.extend(b'\0'*4)
    def finish(self):
        for off,n in self.fix: self.b[off:off+4]=struct.pack('<i',self.labels[n]-off-4)
    def slot(self):
        n=self.slots*8;self.slots+=1;need(self.slots<=510,'STACK_FRAME_LIMIT');return n
    def save(self,n): self.e('48 89 84 24');self.b.extend(p32(n)) # [rsp+disp32] = rax
    def get(self,n): self.e('48 8b 84 24');self.b.extend(p32(n))
    def get_r10(self,n): self.e('4c 8b 94 24');self.b.extend(p32(n))
    def lit(self,n): self.e('48 b8');self.b.extend(p64(n))
    def expr(self,x,env,active):
        self.nodes+=1;need(self.nodes<=8192 and len(active)<=8,'EXPANSION_LIMIT')
        if isinstance(x,str):
            if x in ('true','false'):self.lit(int(x=='true'))
            else:need(x in env,'UNBOUND');self.get(env[x])
            return
        op,*a=x
        if op=='u64':self.lit(int(a[0]));return
        if op=='let':
            self.expr(a[1],env,active);n=self.slot();self.save(n);self.expr(a[2],{**env,a[0]:n},active);return
        if op=='call':
            m,n,*xs=a;need(m=='lifted' and n in self.functions and n not in active and n not in ('main','readword'),'CALL_OUTSIDE_PURE_PROFILE');fn=self.functions[n];need(fn.returns=='u64' and all(t=='u64' for _,t in fn.args),'SIGNATURE');e={}
            for (name,_),v in zip(fn.args,xs):self.expr(v,env,active);slot=self.slot();self.save(slot);e[name]=slot
            self.expr(fn.body,e,(*active,n));return
        if op in ('if','and','or'):
            otherwise,end=self.new(),self.new();self.expr(a[0],env,active);self.e('48 85 c0');self.jump('0f 85' if op=='or' else '0f 84',otherwise);self.expr(a[1],env,active);self.jump('e9',end);self.label(otherwise)
            if op=='if':self.expr(a[2],env,active)
            else:self.lit(int(op=='or'))
            self.label(end);return
        if op=='not':self.expr(a[0],env,active);self.e('48 85 c0 0f 94 c0 48 0f b6 c0');return
        need(op in ('add','sub','mul','band','bor','bxor','shl','lshr','lt','eq'),'EXPRESSION_OUTSIDE_PURE_PROFILE:'+op)
        self.expr(a[0],env,active);n=self.slot();self.save(n);self.expr(a[1],env,active);self.get_r10(n)
        # r10=left, rax=right. Only volatile GPRs are used; r8 is output pointer.
        if op in ('add','mul','band','bor','bxor'):
            self.e({'add':'4c 01 d0','mul':'49 0f af c2','band':'4c 21 d0','bor':'4c 09 d0','bxor':'4c 31 d0'}[op]);return
        if op=='sub':self.e('49 29 c2 4c 89 d0');return
        if op in ('lt','eq'):
            self.e('49 39 c2');self.e('0f 92 c0' if op=='lt' else '0f 94 c0');self.e('48 0f b6 c0');return
        self.e('48 83 f8 40');self.jump('0f 83','shift');self.e('48 89 c1 4c 89 d0');self.e('48 d3 e0' if op=='shl' else '48 d3 e8')

def lower(hlir,arity):
    """Checked source -> code + unwind record. No general-effect or resource claims."""
    need(type(arity) is int and 0<=arity<=4,'ARITY');mods,_,_=oracle.check_sources([hlir],lift.config(arity));need(set(mods)=={'lifted'},'MODULE');fs=mods['lifted'].funcs;fn=fs['fkernel'];need(fn.returns=='u64' and len(fn.args)==arity and all(t=='u64' for _,t in fn.args),'KERNEL_SIGNATURE')
    c=Code(fs);c.e('48 81 ec');c.b.extend(b'\0'*4) # 7-byte prologue
    c.e('48 83 fa');c.b.append(arity);c.jump('0f 85','arity')
    c.e('4d 85 c0');c.jump('0f 84','null')
    if arity:c.e('48 85 c9');c.jump('0f 84','null')
    env={}
    for i,(n,_) in enumerate(fn.args):
        slot=c.slot();c.e('48 8b 41');c.b.append(i*8);c.save(slot);env[n]=slot
    c.expr(fn.body,env,('fkernel',));c.e('49 89 00 31 c0');c.jump('e9','end') # commit only after success
    for label,status in [('shift',1),('arity',2),('null',3)]:
        c.label(label);c.e('b8');c.b.extend(p32(status));c.jump('e9','end')
    c.label('end');c.e('48 81 c4');ep=len(c.b);c.b.extend(b'\0'*4);c.e('c3');need(len(c.b)<65536,'CODE_SIZE_LIMIT')
    frame=align(c.slots*8+8,16)-8;need(8<=frame<=4088,'STACK_FRAME_LIMIT');c.b[3:7]=p32(frame);c.b[ep:ep+4]=p32(frame);c.finish()
    # UNWIND_INFO v1, prologue length 7, two slots, UWOP_ALLOC_LARGE form 0.
    unwind=bytes([1,7,2,0,7,1])+p16(frame//8)
    return bytes(c.b),unwind,{'arity':arity,'stack_slots':c.slots,'stack_bytes':frame,'code_bytes':len(c.b),'expanded_nodes':c.nodes,'status_codes':{'0':'COMPUTED','1':'SHIFT_RANGE','2':'ARITY','3':'NULL_BUFFER'}}

def coff(code,unwind):
    """Three-section AMD64 COFF with native unwind relocations, one public symbol."""
    data=[code,p32(0)+p32(len(code))+p32(0),unwind];names=[b'.text',b'.pdata',b'.xdata'];flags=[0x60500020,0x40300040,0x40300040]
    # mcct_eval (long name), .text (static), .xdata (static). .pdata RVAs use ADDR32NB.
    rel=b''.join(struct.pack('<IIH',off,sym,3) for off,sym in [(0,1),(4,1),(8,2)])
    pos=20+40*3;headers=[];body=bytearray()
    for i,x in enumerate(data):
        raw=pos+len(body);body.extend(x);ro=0;nr=0
        if i==1:ro=pos+len(body);nr=3;body.extend(rel)
        headers.append(struct.pack('<8sIIIIIIHHI',names[i],0,0,len(x),raw,ro,0,nr,0,flags[i]))
    sp=pos+len(body);sym=struct.pack('<8sIhHBB',b'\0'*4+p32(4),0,1,0x20,2,0)
    sym+=struct.pack('<8sIhHBB',b'.text',0,1,0,3,0)+struct.pack('<8sIhHBB',b'.xdata',0,3,0,3,0)
    st=b'mcct_eval\0';return struct.pack('<HHIIIHH',0x8664,3,0,sp,3,0,0)+b''.join(headers)+body+sym+p32(4+len(st))+st

def pe(code,unwind):
    """Direct PE32+ DLL. Fixed preferred base, no entry, no imports, no absolute code addresses."""
    text=0x1000;rd=align(text+len(code),0x1000);pd=rd+0x1000;xd=pd+0x1000
    dll=b'mcct.dll\0';exp=b'mcct_eval\0';exports=struct.pack('<IIHHIIIIIII',0,0,0,0,rd+50,1,1,1,rd+40,rd+44,rd+48)+p32(text)+p32(rd+50+len(dll))+p16(0)+dll+exp
    pdata=p32(text)+p32(text+len(code))+p32(xd)
    secs=[(b'.text',text,code,0x60000020),(b'.rdata',rd,exports,0x40000040),(b'.pdata',pd,pdata,0x40000040),(b'.xdata',xd,unwind,0x40000040)]
    hdr=align(0x80+4+20+240+40*len(secs),0x200);dos=bytearray(0x80);dos[:2]=b'MZ';dos[60:64]=p32(0x80)
    opt=bytearray(240)
    def w(off,fmt,*v):struct.pack_into('<'+fmt,opt,off,*v)
    w(0,'H',0x20b);w(4,'III',align(len(code),512),sum(align(len(s[2]),512) for s in secs[1:]),0);w(16,'II',0,text);w(24,'Q',0x180000000);w(32,'II',4096,512);w(40,'HHHHHH',6,0,0,0,6,0);w(56,'III',xd+4096,hdr,0);w(68,'HH',3,0x100);w(72,'QQQQ',0x100000,0x1000,0x100000,0x1000);w(108,'I',16);w(112,'II',rd,len(exports));w(112+3*8,'II',pd,len(pdata))
    pos=hdr;sh=[];body=bytearray()
    for name,rva,b,flag in secs:
        size=align(len(b),512);sh.append(struct.pack('<8sIIIIIIHHI',name,len(b),rva,size,pos,0,0,0,0,flag));body.extend(b);body.extend(b'\0'*(size-len(b)));pos+=size
    head=bytes(dos)+b'PE\0\0'+struct.pack('<HHIIIHH',0x8664,len(secs),0,0,0,240,0x2023)+opt+b''.join(sh)
    return head.ljust(hdr,b'\0')+body

def build(raw):
    hl,a=lift.lift(raw);code,unwind,meta=lower(hl,a);return {'lifted.hlir':hl,'kernel.text':code,'kernel.unwind':unwind,'kernel.obj':coff(code,unwind),'kernel.dll':pe(code,unwind)},meta
