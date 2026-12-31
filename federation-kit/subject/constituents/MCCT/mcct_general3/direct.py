"""Direct Linux x86-64 ELF realization of the existing region.v2 semantics.
No C/assembler/external linker. Source-bound relocatable code fragments; private
stack ABI; bounded mmap-backed region. Hosted builder, not self-hosted.
"""
import hashlib, struct, subprocess, sys, platform
from pathlib import Path
from mcct_general2.frontend import validate_image, canonical, root
from mosaic_mcct.selfhost.native import Emitter
from mosaic_mcct.hlir2.portable.application import executable

SCHEMA='mcct.general.x86.fragment.v1'
ABI='mcct.general.x86.linux.direct.v1'
BOUND={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED'}
STOPS={1:('INPUT_REFUSED','INPUT_LIMIT'),2:('RESOURCE_HELD','FUEL'),3:('RESOURCE_HELD','CALL_DEPTH'),4:('RESOURCE_HELD','LOOP_LIMIT'),5:('RESOURCE_HELD','HEAP_CELLS'),6:('RESOURCE_HELD','ALLOCATIONS'),7:('REFUSED','REQUIRE'),8:('REFUSED','SHIFT_RANGE'),9:('REFUSED','BOUNDS'),10:('REFUSED','INPUT_BOUNDS'),11:('REFUSED','OUTPUT_BOUNDS'),12:('REFUSED','OUTPUT_BYTE'),13:('ENVIRONMENT_FAILURE','NATIVE_IO_OR_MAP'),14:('ENVIRONMENT_FAILURE','INTERNAL_REF')}
CODES={reason:k for k,(_,reason) in STOPS.items()}
MAX_STACK=4*1024*1024

def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def align(n,a):return (n+a-1)//a*a
def symbol(m,f):return 'fn:'+m+':'+f
def fail(reason):return 'stop:'+str(CODES[reason])

class E(Emitter):
    def __init__(self,namespace):super().__init__();self.namespace=namespace
    def fresh(self):return self.namespace+':'+super().fresh()
    def call(self,name):self.branch(b'\xe8',name)
    def get(self,r,base,k):self.m64(0x8b,r,base,k)
    def put(self,r,base,k):self.m64(0x89,r,base,k)
    def fuel(self):self.test(14);self.jcc(0x84,fail('FUEL'));self.imm(5,14,1)
    def stopif(self,cc,reason):self.jcc(cc,fail(reason))

# R12 mapping base; R13 input size; R14 fuel; R15 active calls. RBP stack frame.
# Mapping layout only depends on resource configuration; mmap zero-initializes.
def layout(lim):
    count=lim['allocations'];h=lim['heap_cells'];ni=lim['input_max']
    offs=16;lengths=offs+8*(count+1);heap=lengths+8*(count+1);raw=heap+8*h;out=align(raw+ni+1,8);end=align(out+max(8,h),4096)
    return {'used':0,'count':8,'offsets':offs,'lengths':lengths,'heap':heap,'input':raw,'output':out,'stack_start':end}

class Lower:
    def __init__(self,e,lim,lay):self.e=e;self.lim=lim;self.lay=lay;self.slots=0
    def slot(self):self.slots+=1;return -8*self.slots
    def spill(self):p=self.slot();self.e.put(0,5,p);return p
    def restore(self,p,r=0):self.e.get(r,5,p)
    def expr(self,x,env):
        e=self.e;l=self.lim;op=x['op'];e.fuel()
        def ev(y):self.expr(y,env)
        def sub(k):ev(x[k])
        if op=='const':e.const(0,x['value']);return
        if op=='var':self.restore(env[x['name']]);return
        if op=='let':sub('value');p=self.spill();self.expr(x['body'],{**env,x['name']:p});return
        if op=='if':
            no,end=e.fresh(),e.fresh();sub('condition');e.test(0);e.jcc(0x84,no);sub('yes');e.j(end);e.label(no);sub('no');e.label(end);return
        if op=='require':sub('condition');e.test(0);e.stopif(0x84,'REQUIRE');sub('body');return
        if op=='fold':
            sub('count');e.imm(7,0,l['loop_limit']);e.stopif(0x87,'LOOP_LIMIT');count=self.spill();sub('initial');val=self.spill();e.zero(0);idx=self.spill();start,end=e.fresh(),e.fresh();e.label(start);self.restore(idx);self.restore(count,1);e.cmp(0,1);e.jcc(0x83,end);self.expr(x['body'],{**env,x['index']:idx,x['acc']:val});e.put(0,5,val);self.restore(idx);e.imm(0,0,1);e.put(0,5,idx);e.j(start);e.label(end);self.restore(val);return
        if op=='while':
            sub('initial');val=self.spill();e.zero(0);idx=self.spill();start,end=e.fresh(),e.fresh();e.label(start);scope={**env,x['name']:val};self.expr(x['condition'],scope);e.test(0);e.jcc(0x84,end);self.restore(idx);e.imm(7,0,l['loop_limit']);e.stopif(0x83,'LOOP_LIMIT');self.expr(x['body'],scope);e.put(0,5,val);self.restore(idx);e.imm(0,0,1);e.put(0,5,idx);e.j(start);e.label(end);self.restore(val);return
        if op in ('and','or'):
            end=e.fresh();ev(x['args'][0]);e.test(0);e.jcc(0x84 if op=='and' else 0x85,end);ev(x['args'][1]);e.label(end);return
        args=[]
        for y in x['args']:ev(y);args.append(self.spill())
        if op=='call':
            # Push left to right AFTER evaluation; callee sees reverse order.
            for p in args:self.restore(p);e.push(0)
            e.call(symbol(x['module'],x['function']))
            if args:e.imm(0,4,8*len(args))
            return
        if op=='record':
            e.const(0,len(args));e.call('rt:alloc');ref=self.spill()
            for i,p in enumerate(args):self.restore(ref);e.const(1,i);self.restore(p,2);e.call('rt:store')
            self.restore(ref);return
        for p,r in zip(args,(0,1,2)):self.restore(p,r)
        if op=='alloc':e.call('rt:alloc');return
        if op=='field':e.const(1,x['index']);e.call('rt:load');return
        if op in ('length','load','store'):e.call('rt:'+op);return
        if op=='input_len':e.mov(0,13);return
        if op=='input_byte':e.cmp(0,13);e.stopif(0x83,'INPUT_BOUNDS');e.add(0,12);e.load8(0,0,self.lay['input']);return
        if op=='not':e.test(0);e.setcc(0x94);return
        if op in ('lt','eq'):e.cmp(0,1);e.setcc(0x92 if op=='lt' else 0x94);return
        if op in ('shl','lshr'):e.imm(7,1,64);e.stopif(0x83,'SHIFT_RANGE');e.raw(0x48,0xd3,0xe0 if op=='shl' else 0xe8);return
        if op=='mul':e.raw(0x48,0x0f,0xaf,0xc1);return
        e.rr({'add':1,'sub':0x29,'band':0x21,'bor':9,'bxor':0x31}[op],0,1)


def fragment(e,name,frames):
    need(len(e.labels)==len(set(e.labels)),'DUPLICATE_SYMBOL')
    return {'schema':SCHEMA,'name':name,'code_hex':bytes(e.b).hex(),'symbols':dict(sorted(e.labels.items())),'relocations':[{'offset':a,'target':t,'kind':'PCREL32'} for a,t in e.fix],'frames':frames}

def module_fragment(obj,lim,lay):
    e=E('m:'+obj['module']);frames={}
    for name,fn in sorted(obj['functions'].items()):
        sym=symbol(obj['module'],name);e.label(sym);e.imm(7,15,lim['call_depth']);e.stopif(0x83,'CALL_DEPTH');e.imm(0,15,1)
        e.push(5);e.mov(5,4);e.imm(5,4,0);frame_patch=len(e.b)-4
        lower=Lower(e,lim,lay);n=len(fn['params']);env={k:16+8*(n-i-1) for i,(k,t) in enumerate(fn['params'])};lower.expr(fn['body'],env)
        frame=align(lower.slots*8,16);struct.pack_into('<i',e.b,frame_patch,frame);frames[sym]=frame
        e.imm(5,15,1);e.mov(4,5);e.pop(5);e.raw(0xc3)
    return fragment(e,'module-'+obj['module'],frames)

def runtime_fragment(image,lay,stack_bytes):
    lim=image['config']['limits'];e=E('runtime');e.label('rt:entry')
    # mmap(NULL, len, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0)
    total=lay['stack_start']+stack_bytes;e.zero(7);e.const(6,total);e.const(2,3);e.const(10,0x22);e.const(8,-1);e.zero(9);e.syscall(9);e.test(0);e.stopif(0x88,'NATIVE_IO_OR_MAP');e.mov(12,0);e.addr(4,12,total);e.zero(13);e.zero(15);e.const(14,lim['fuel'])
    e.label('rt:read');e.zero(7);e.addr(6,12,lay['input']);e.add(6,13);e.const(2,lim['input_max']+1);e.sub(2,13);e.syscall(0);e.test(0);e.stopif(0x88,'NATIVE_IO_OR_MAP');e.jcc(0x84,'rt:compute');e.add(13,0);e.imm(7,13,lim['input_max']);e.stopif(0x87,'INPUT_LIMIT');e.j('rt:read')
    m,f=image['config']['entry'];e.label('rt:compute');e.call(symbol(m,f));ret=next(o['functions'][f]['returns'] for o in image['objects'] if o['module']==m)
    if ret=='u64':e.put(0,12,lay['output']);e.const(13,8)
    else:
        # Resolve the output record, retain buffer handle in R15 and length in R13.
        e.push(0);e.zero(1);e.call('rt:load');e.mov(15,0);e.pop(0);e.const(1,1);e.call('rt:load');e.mov(13,0);e.mov(0,15);e.call('rt:length');e.cmp(13,0);e.stopif(0x87,'OUTPUT_BOUNDS')
        # Validate and stage entirely in memory before the first stdout write.
        e.zero(14);e.label('rt:pack');e.cmp(14,13);e.jcc(0x83,'rt:write_start');e.mov(0,15);e.mov(1,14);e.call('rt:load');e.imm(7,0,255);e.stopif(0x87,'OUTPUT_BYTE');e.addr(3,12,lay['output']);e.add(3,14);e.store8(0,3,0);e.imm(0,14,1);e.j('rt:pack')
    e.label('rt:write_start');e.zero(14);e.label('rt:write');e.cmp(14,13);e.jcc(0x83,'rt:success');e.const(7,1);e.addr(6,12,lay['output']);e.add(6,14);e.mov(2,13);e.sub(2,14);e.syscall(1);e.test(0);e.stopif(0x8e,'NATIVE_IO_OR_MAP');e.add(14,0);e.j('rt:write')
    e.label('rt:success');e.zero(7);e.syscall(60);e.raw(0x0f,0x0b)
    for code in STOPS:e.label('stop:'+str(code));e.const(7,code);e.syscall(60);e.raw(0x0f,0x0b)
    # Allocation n in RAX; checks in the same order as source semantics.
    e.label('rt:alloc');e.get(3,12,lay['used']);e.const(8,lim['heap_cells']);e.sub(8,3);e.cmp(0,8);e.stopif(0x87,'HEAP_CELLS');e.get(9,12,lay['count']);e.imm(7,9,lim['allocations']);e.stopif(0x83,'ALLOCATIONS');e.imm(0,9,1);e.put(9,12,lay['count']);e.mov(8,9);e.scale(8,8);e.add(8,12);e.put(3,8,lay['offsets']);e.put(0,8,lay['lengths']);e.add(3,0);e.put(3,12,lay['used']);e.mov(0,9);e.raw(0xc3)
    # Validate handle, compute pointer to its metadata in R8, preserve RCX/RDX.
    e.label('rt:meta');e.test(0);e.stopif(0x84,'INTERNAL_REF');e.get(9,12,lay['count']);e.cmp(0,9);e.stopif(0x87,'INTERNAL_REF');e.mov(8,0);e.scale(8,8);e.add(8,12);e.raw(0xc3)
    e.label('rt:length');e.call('rt:meta');e.get(0,8,lay['lengths']);e.raw(0xc3)
    e.label('rt:address');e.call('rt:meta');e.get(9,8,lay['lengths']);e.cmp(1,9);e.stopif(0x83,'BOUNDS');e.get(0,8,lay['offsets']);e.add(0,1);e.scale(0,8);e.add(0,12);e.raw(0xc3)
    e.label('rt:load');e.call('rt:address');e.get(0,0,lay['heap']);e.raw(0xc3)
    e.label('rt:store');e.call('rt:address');e.put(2,0,lay['heap']);e.mov(0,2);e.raw(0xc3)
    return fragment(e,'runtime',{})

def link_fragments(frags):
    """Internal link of freshly emitted fragments, not an arbitrary object loader."""
    code=bytearray();symbols={};relocs=[];regions=[]
    for f in frags:
        b=bytes.fromhex(f['code_hex']);base=len(code);code.extend(b);regions.append({'name':f['name'],'offset':base,'bytes':len(b),'fragment_sha256':sha(b)})
        for name,offset in f['symbols'].items():need(name not in symbols and 0<=offset<len(b),'SYMBOL');symbols[name]=base+offset
        seen=set()
        for r in f['relocations']:
            p=r['offset'];need(r['kind']=='PCREL32' and 0<=p<=len(b)-4 and p not in seen and b[p:p+4]==bytes(4),'RELOCATION');seen.add(p);relocs.append((base+p,r['target']))
    for at,target in relocs:
        need(target in symbols,'UNRESOLVED_SYMBOL');d=symbols[target]-at-4;need(-(1<<31)<=d<(1<<31),'RELOCATION_RANGE');struct.pack_into('<i',code,at,d)
    need(symbols.get('rt:entry')==0,'ENTRY');return bytes(code),regions,len(relocs)

def build(image):
    image=validate_image(image);lim=image['config']['limits'];lay=layout(lim);mods=[module_fragment(o,lim,lay) for o in image['objects']];max_frame=max(v for m in mods for v in m['frames'].values());stack=align((max_frame+16*8+16)*lim['call_depth']+4096,4096);need(stack<=MAX_STACK,'DIRECT_STACK_ENVELOPE_HELD');frags=[runtime_fragment(image,lay,stack),*mods];code,regions,nrel=link_fragments(frags);elf=executable(code)
    receipt={'schema':'mcct.general.x86.build.v1','abi':ABI,'image_root':image['image_root'],'elf_sha256':sha(elf),'elf_bytes':len(elf),'code_sha256':sha(code),'code_bytes':len(code),'regions':regions,'relocations':nrel,'stack_bytes':stack,'max_frame_bytes':max_frame,'layout':lay,'fragment_roots':{f['name']:root('MCCT.GENERAL.X86.FRAGMENT.V1',f) for f in frags},'external_tools_on_emission':False,'hosted_python_builder':True,'syscalls':['mmap','read(fd0)','write(fd1)','exit'],**BOUND}
    return elf,frags,receipt

def write(image,out):
    elf,frags,receipt=build(image);d=Path(out);d.mkdir(parents=True,exist_ok=False);p=d/'entry.elf';p.write_bytes(elf);p.chmod(0o755)
    for f in frags:(d/(f['name']+'.fragment.json')).write_bytes(canonical(f)+b'\n')
    (d/'build.json').write_bytes(canonical(receipt)+b'\n');return p

def run(path,raw,returns):
    if sys.platform!='linux' or platform.machine()!='x86_64':return {'status':'ENVIRONMENT_FAILURE','reason':'NATIVE_HOST'}
    try:p=subprocess.run([str(Path(path).resolve())],input=raw,capture_output=True,timeout=30)
    except (OSError,subprocess.TimeoutExpired):return {'status':'ENVIRONMENT_FAILURE','reason':'NATIVE_PROCESS'}
    if p.stderr:return {'status':'ENVIRONMENT_FAILURE','reason':'NATIVE_STDERR'}
    if p.returncode:
        if p.returncode in STOPS and not p.stdout:
            s,r=STOPS[p.returncode];return {'status':s,'reason':r}
        return {'status':'ENVIRONMENT_FAILURE','reason':'NATIVE_EXIT_OR_PARTIAL_OUTPUT'}
    if returns=='u64':
        if len(p.stdout)!=8:return {'status':'ENVIRONMENT_FAILURE','reason':'NATIVE_OUTPUT_SHAPE'}
        return {'status':'COMPUTED','value':int.from_bytes(p.stdout,'little')}
    return {'status':'COMPUTED','output_hex':p.stdout.hex()}

def returns(image):
    m,f=image['config']['entry'];return next(o['functions'][f]['returns'] for o in image['objects'] if o['module']==m)
