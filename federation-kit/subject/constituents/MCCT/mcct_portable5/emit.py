"""Direct general-region Linux AArch64/RV64IM images. Hosted checked-IR lowering.
Private stack argument ABI; static zero-filled RW segment, separate bounded stack.
No external assembler, linker, libc or dynamic loader in emission.
"""
import struct,hashlib
from mcct_general2.frontend import validate_image
from mcct_risc5.emit import Encoder,TARGETS,align,need
from mcct_general3.direct import STOPS,CODES
BASE=0x400000; DATA=0x4000000; PAGE=65536; TEXT=PAGE
MAX_CODE=32*1024*1024; MAX_STACK=4*1024*1024

def stop(s):return '.Lstop'+str(CODES[s])

def sym(m,n):return 'fn_'+str(len(m))+'_'+m+'_'+n

def layout(l):
    heap=align(128+16*(l['allocations']+1),8); inp=heap+8*l['heap_cells']; out=align(inp+l['input_max']+1,8)
    return dict(heap=heap,input=inp,output=out,stack=align(out+max(8,l['heap_cells']),16))

class Machine(Encoder):
    def __init__(self,target):
        super().__init__(target);self.reg=list(range(8)) if self.arm else list(range(10,18));self.g=19 if self.arm else 18;self.lr=30 if self.arm else 1
        self.scratch=16 if self.arm else 28;self.jtmp=17 if self.arm else 31
    def copy(self,d,s):self.imm(d,s,0)
    def address(self,d,s,k):
        if 0<=k<=2047:self.imm(d,s,k)
        else:
            need(d!=self.scratch and s!=self.scratch,'ADDRESS_SCRATCH');self.const(self.scratch,k);self.copy(d,s);self.bin('add',d,d,self.scratch)
    def slot(self,write,d,s,k):
        if k<=2040:self.mem(write,d,s,k)
        else:
            # Reserved scratch/jtmp never carry a semantic operand.
            need(d not in (self.scratch,self.jtmp) and s not in (self.scratch,self.jtmp),'MEM_SCRATCH')
            self.address(self.jtmp,s,k);self.mem(write,d,self.jtmp,0)
    def stack_adjust(self,k):
        # Split adjustments into aligned encodable chunks (also preserves SP semantics).
        while k:
            n=min(abs(k),2032)*(1 if k>0 else -1);self.imm(self.sp,self.sp,n);k-=n
    def byte(self,write,d,s):
        if self.arm:self.put((0x39000000 if write else 0x39400000)|(s<<5)|d,f'{"strb" if write else "ldrb"} w{d}, [{self.r(s)}]')
        elif write:self.put((d<<20)|(s<<15)|0x23,f'sb {self.r(d)}, 0({self.r(s)})')
        else:self.put(self.rv_i(3,d,4,s,0),f'lbu {self.r(d)}, 0({self.r(s)})')
    def transfer(self,n,call=False):
        if self.arm:
            self.fix.append((len(self.words),'call' if call else 'jump',n));self.put(0x94000000 if call else 0x14000000,('bl ' if call else 'b ')+n)
        else:
            i=len(self.words);self.fix.append((i,'longcall' if call else 'longjump',n));self.put((self.jtmp<<7)|0x17,'');self.put(self.rv_i(0x67,self.lr if call else 0,0,self.jtmp,0),'')
    def jump(self,n):self.transfer(n)
    def call(self,n):self.transfer(n,True)
    def branch(self,op,s,t,n):
        skip=self.new();inv={'eq':'ne','ne':'eq','ult':'uge','uge':'ult'}[op]
        if self.arm:
            self.put(0xeb00001f|(t<<16)|(s<<5),f'cmp {self.r(s)}, {self.r(t)}')
            cond={'eq':0,'ne':1,'uge':2,'ult':3}[inv];self.put(0x54000000|(2<<5)|cond,f'b.{ {"eq":"eq","ne":"ne","uge":"hs","ult":"lo"}[inv]} {skip}')
        else:
            f={'eq':0,'ne':1,'ult':6,'uge':7}[inv];self.put((t<<20)|(s<<15)|(f<<12)|(6<<8)|0x63,f'{ {"eq":"beq","ne":"bne","ult":"bltu","uge":"bgeu"}[inv]} {self.r(s)}, {self.r(t)}, {skip}')
        self.jump(n);self.label(skip)
    def syscall(self,n):
        self.const(8 if self.arm else 17,n);self.put(0xd4000001 if self.arm else 0x73,'svc #0' if self.arm else 'ecall')
    def finish(self):
        # Assembly lines also contain labels; reconstruct instruction line indices.
        idx=[i for i,x in enumerate(self.lines) if not x.endswith(':')];need(len(idx)==len(self.words),'ASM_MAP')
        for i,k,n in self.fix:
            off=self.labels[n]-4*i;need(off%4==0,'RELOCATION_ALIGNMENT')
            if self.arm:
                need(-(1<<27)<=off<(1<<27),'ARM_BRANCH_RANGE');self.words[i]|=(off//4)&0x3ffffff
            else:
                hi=(off+2048)>>12;lo=off-(hi<<12);need(-(1<<19)<=hi<(1<<19),'RV_BRANCH_RANGE')
                self.words[i]|=(hi&0xfffff)<<12;self.words[i+1]|=(lo&4095)<<20
                self.lines[idx[i]]=f'auipc x{self.jtmp}, {hi&0xfffff}'
                self.lines[idx[i+1]]=f'jalr x{self.lr if k=="longcall" else 0}, {lo}(x{self.jtmp})'
        code=struct.pack('<'+'I'*len(self.words),*self.words);need(0<len(code)<MAX_CODE,'CODE_ENVELOPE')
        asm='.text\n'+('' if self.arm else '.option norvc\n.option norelax\n')+'.globl _start\n_start:\n'+'\n'.join(self.lines)+'\n.section .note.GNU-stack,"",%progbits\n';return code,asm.encode('ascii')

class Lower:
    def __init__(self,e,lim,lay):self.e=e;self.l=lim;self.lay=lay;self.slots=1
    def slot(self):p=self.slots*8;self.slots+=1;return p
    def save(self,p=None,r=0):
        if p is None:p=self.slot()
        self.e.slot(True,self.e.reg[r],self.e.sp,p);return p
    def load(self,p,r=0):self.e.slot(False,self.e.reg[r],self.e.sp,p)
    def fuel(self):
        e=self.e;r=e.reg;e.mem(False,r[4],e.g,0);e.branch('eq',r[4],e.zero,stop('FUEL'));e.imm(r[4],r[4],-1);e.mem(True,r[4],e.g,0)
    def expr(self,x,env):
        e=self.e;r=e.reg;a,b,c,d,t,u,v,w=r;z=e.zero;op=x['op'];self.fuel()
        def sub(k):self.expr(x[k],env)
        def ev(y):self.expr(y,env)
        if op=='const':e.const(a,x['value']);return
        if op=='var':self.load(env[x['name']]);return
        if op=='let':sub('value');p=self.save();self.expr(x['body'],{**env,x['name']:p});return
        if op=='if':
            no,end=e.new(),e.new();sub('condition');e.branch('eq',a,z,no);sub('yes');e.jump(end);e.label(no);sub('no');e.label(end);return
        if op=='require':sub('condition');e.branch('eq',a,z,stop('REQUIRE'));sub('body');return
        if op in ('and','or'):
            end=e.new();ev(x['args'][0]);e.branch('eq' if op=='and' else 'ne',a,z,end);ev(x['args'][1]);e.label(end);return
        if op in ('fold','while'):
            if op=='fold':
                sub('count');e.const(b,self.l['loop_limit']);e.branch('ult',b,a,stop('LOOP_LIMIT'));count=self.save();sub('initial');val=self.save();scope={**env,x['acc']:val};idx=self.slot();scope[x['index']]=idx
            else:sub('initial');val=self.save();scope={**env,x['name']:val};idx=self.slot()
            e.const(a,0);self.save(idx);start,end=e.new(),e.new();e.label(start)
            if op=='fold':self.load(idx);self.load(count,1);e.branch('uge',a,b,end)
            else:
                self.expr(x['condition'],scope);e.branch('eq',a,z,end);self.load(idx);e.const(b,self.l['loop_limit']);e.branch('uge',a,b,stop('LOOP_LIMIT'))
            self.expr(x['body'],scope);self.save(val);self.load(idx);e.imm(a,a,1);self.save(idx);e.jump(start);e.label(end);self.load(val);return
        args=[]
        for y in x['args']:ev(y);args.append(self.save())
        if op=='call':
            # Allocate contiguous argument block after all evaluation temporaries.
            first=self.slots*8
            for p in args:self.load(p);self.save()
            e.address(a,e.sp,first);e.call(sym(x['module'],x['function']));return
        if op=='record':
            e.const(a,len(args));e.call('rt_alloc');p=self.save()
            for i,q in enumerate(args):self.load(p);e.const(b,i);self.load(q,2);e.call('rt_store')
            self.load(p);return
        for p,i in zip(args,range(3)):self.load(p,i)
        if op=='alloc':e.call('rt_alloc');return
        if op=='field':e.const(b,x['index']);e.call('rt_load');return
        if op in ('length','load','store'):e.call('rt_'+op);return
        if op=='input_len':e.mem(False,a,e.g,32);return
        if op=='input_byte':
            e.mem(False,b,e.g,32);e.branch('uge',a,b,stop('INPUT_BOUNDS'));e.address(b,e.g,self.lay['input']);e.bin('add',b,b,a);e.byte(False,a,b);return
        if op in ('not','lt','eq'):
            yes,end=e.new(),e.new();e.branch('eq' if op in ('not','eq') else 'ult',a,z if op=='not' else b,yes);e.const(a,0);e.jump(end);e.label(yes);e.const(a,1);e.label(end);return
        if op in ('shl','lshr'):e.const(c,64);e.branch('uge',b,c,stop('SHIFT_RANGE'))
        e.bin(op,a,a,b)

def runtime(e,l,lay,entry,returns,stack):
    a,b,c,d,t,u,v,w=e.reg;g=e.g;z=e.zero
    # The fixed data segment is loader-zeroed. Use its own aligned stack.
    e.const(g,DATA);e.const(t,DATA+lay['stack']+stack);e.copy(e.sp,t);e.const(a,l['fuel']);e.mem(True,a,g,0)
    e.label('rt_read');e.mem(False,d,g,32);e.const(a,0);e.address(b,g,lay['input']);e.bin('add',b,b,d);e.const(c,l['input_max']+1);e.bin('sub',c,c,d);e.syscall(63)
    e.const(t,1<<63);e.branch('uge',a,t,stop('NATIVE_IO_OR_MAP'));e.branch('eq',a,z,'rt_compute');e.mem(False,d,g,32);e.bin('add',d,d,a);e.const(t,l['input_max']+1);e.branch('uge',d,t,stop('INPUT_LIMIT'));e.mem(True,d,g,32);e.jump('rt_read')
    e.label('rt_compute');e.call(sym(*entry))
    # Scratch globals at 40=out length, 48=out cursor, 56=ref, 64=record.
    if returns=='u64':e.slot(True,a,g,lay['output']);e.const(a,8);e.mem(True,a,g,40)
    else:
        e.mem(True,a,g,64);e.const(b,0);e.call('rt_load');e.mem(True,a,g,56);e.mem(False,a,g,64);e.const(b,1);e.call('rt_load');e.mem(True,a,g,40);e.mem(False,a,g,56);e.call('rt_length');e.mem(False,b,g,40);e.branch('ult',a,b,stop('OUTPUT_BOUNDS'))
        e.label('rt_pack');e.mem(False,b,g,48);e.mem(False,c,g,40);e.branch('uge',b,c,'rt_packed');e.mem(False,a,g,56);e.call('rt_load');e.const(b,256);e.branch('uge',a,b,stop('OUTPUT_BYTE'));e.mem(False,b,g,48);e.address(c,g,lay['output']);e.bin('add',c,c,b);e.byte(True,a,c);e.imm(b,b,1);e.mem(True,b,g,48);e.jump('rt_pack');e.label('rt_packed')
    e.const(a,0);e.mem(True,a,g,48);e.label('rt_write');e.mem(False,d,g,48);e.mem(False,c,g,40);e.branch('uge',d,c,'rt_success');e.bin('sub',c,c,d);e.address(b,g,lay['output']);e.bin('add',b,b,d);e.const(a,1);e.syscall(64);e.branch('eq',a,z,stop('NATIVE_IO_OR_MAP'));e.const(t,1<<63);e.branch('uge',a,t,stop('NATIVE_IO_OR_MAP'));e.mem(False,d,g,48);e.bin('add',d,d,a);e.mem(True,d,g,48);e.jump('rt_write')
    e.label('rt_success');e.const(a,0);e.syscall(93);e.jump('rt_success')
    for k in STOPS:e.label('.Lstop'+str(k));e.const(a,k);e.syscall(93);e.jump('.Lstop'+str(k))
    # allocation: opaque handle, two metadata words (offset in cells, length)
    e.label('rt_alloc');e.mem(False,d,g,16);e.const(t,l['heap_cells']);e.bin('sub',t,t,d);e.branch('ult',t,a,stop('HEAP_CELLS'));e.mem(False,u,g,24);e.const(t,l['allocations']);e.branch('uge',u,t,stop('ALLOCATIONS'));e.imm(u,u,1);e.mem(True,u,g,24);e.const(t,4);e.bin('shl',v,u,t);e.address(t,g,128);e.bin('add',v,v,t);e.mem(True,d,v,0);e.mem(True,a,v,8);e.bin('add',d,d,a);e.mem(True,d,g,16);e.copy(a,u);e.ret()
    def meta():
        e.branch('eq',a,z,stop('INTERNAL_REF'));e.mem(False,t,g,24);e.branch('ult',t,a,stop('INTERNAL_REF'));e.const(t,4);e.bin('shl',v,a,t);e.address(t,g,128);e.bin('add',v,v,t)
    e.label('rt_length');meta();e.mem(False,a,v,8);e.ret()
    def cell():
        meta();e.mem(False,t,v,8);e.branch('uge',b,t,stop('BOUNDS'));e.mem(False,t,v,0);e.bin('add',t,t,b);e.const(u,3);e.bin('shl',t,t,u);e.address(v,g,lay['heap']);e.bin('add',v,v,t)
    e.label('rt_load');cell();e.mem(False,a,v,0);e.ret()
    e.label('rt_store');cell();e.mem(True,c,v,0);e.copy(a,c);e.ret()

def elf(code,machine,data_bytes):
    # ET_EXEC: 64 KiB alignment supports 4/16/64 KiB page Linux kernels.
    # Empty file-backed data segment at offset zero, entirely zero-fill.
    header=b'\x7fELF\x02\x01\x01'+bytes(9)+struct.pack('<HHIQQQIHHHHHH',2,machine,1,BASE+TEXT,64,0,0,64,56,3,0,0,0)
    ph=lambda typ,flags,off,va,fs,ms,al:struct.pack('<IIQQQQQQ',typ,flags,off,va,va,fs,ms,al)
    return (header+ph(1,5,0,BASE,TEXT+len(code),TEXT+len(code),PAGE)+ph(1,6,0,DATA,0,data_bytes,PAGE)+ph(0x6474e551,6,0,0,0,0,16)).ljust(TEXT,b'\0')+code

def lower_plan(image,target):
    image=validate_image(image);l=image['config']['limits'];lay=layout(l);entry=image['config']['entry'];ret=next(o['functions'][entry[1]]['returns'] for o in image['objects'] if o['module']==entry[0]);frames={};parts=[]
    # Separate function code streams, merge before relocation; precompute each frame.
    for o in image['objects']:
        for name,fn in sorted(o['functions'].items()):
            e=Machine(target);low=Lower(e,l,lay);env={};a,b,c,d,t,u,v,w=e.reg
            for i,(n,_) in enumerate(fn['params']):
                e.mem(False,b,a,i*8);env[n]=low.save(r=1)
            low.expr(fn['body'],env);frame=align(low.slots*8,16);frames[sym(o['module'],name)]=frame;need(frame<=MAX_STACK,'FRAME')
            ep=Machine(target);ep.label(sym(o['module'],name));ep.mem(False,t,ep.g,8);ep.const(u,l['call_depth']);ep.branch('uge',t,u,stop('CALL_DEPTH'));ep.imm(t,t,1);ep.mem(True,t,ep.g,8);ep.stack_adjust(-frame);ep.mem(True,ep.lr,ep.sp,0)
            # Merge with label names globally unique per function. Rename local labels.
            parts.append((ep,e,frame,sym(o['module'],name)))
    stack=align(max(frames.values())*l['call_depth']+4096,16);need(stack<=MAX_STACK,'STACK_ENVELOPE');total=lay['stack']+stack;root=Machine(target);runtime(root,l,lay,entry,ret,stack)
    def merge(p,prefix):
        off=len(root.words);ren=lambda n:prefix+n if n.startswith('.Lmcct') else n
        for n,k in p.labels.items():need(ren(n) not in root.labels,'LABEL');root.labels[ren(n)]=4*off+k
        root.words.extend(p.words);root.fix.extend((i+off,k,ren(n)) for i,k,n in p.fix)
        import re
        root.lines.extend(re.sub(r'\.Lmcct\d+',lambda m:ren(m.group()),s) for s in p.lines)
    for ep,e,frame,n in parts:
        merge(ep,n+'_p');merge(e,n+'_b');t=root.reg[4];root.mem(False,t,root.g,8);root.imm(t,t,-1);root.mem(True,t,root.g,8);root.mem(False,root.lr,root.sp,0);root.stack_adjust(frame);root.ret()
    meta={'target':target,'returns':ret,'image_root':image['image_root'],'code_bytes':4*len(root.words),'functions':len(frames),'frames':frames,'stack_bytes':stack,'data_bytes':total,'layout':lay,'relocations':len(root.fix),'standing':'INFORMATION_ONLY','authority_effect':'NONE'}
    return root,meta

def build(image,target):
    root,meta=lower_plan(image,target);code,asm=root.finish();need(BASE+TEXT+len(code)<DATA,'SEGMENT_OVERLAP');binary=elf(code,TARGETS[target][1],meta['data_bytes'])
    meta['elf_sha256']=hashlib.sha256(binary).hexdigest()
    return {'entry.elf':binary,'entry.text':code,'entry.s':asm},meta
