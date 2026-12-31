"""Bounded federation scheduling: HLIR wire contract and independent Python oracle.
The decision DISPATCH_LOCAL is not constitutional authority or an effect grant.
"""
import struct
from pathlib import Path
import ucm02 as u

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'fixtures/native/scheduler.hlir'
MAGIC = b'UCM02SC1'
CAP = 64
EFFECTS = {'PURE_LOCAL_FIXTURE': 0, 'READ_ONLY': 1, 'EXTERNAL_AUTHORITY': 2, 'EXTERNAL_EFFECT': 3}
STATES = {'MATCHED': 1, 'DISAGREED': 2, 'PROVIDER_FAILURE': 3, 'HELD': 4, 'DEPENDENCY_HELD': 5}
DECISIONS = {1:'DISPATCH_LOCAL', 2:'EXTERNAL_COMPETENT_DECISION', 3:'UNSUPPORTED_EFFECT', 4:'DEPENDENCY_HELD'}
CONFIG = {'entry':['sched','main'], 'limits':dict(fuel=100_000_000, heap_cells=1024, allocations=128, call_depth=24, loop_limit=64, input_max=544)}

def words(*a):
    return struct.pack('<'+'Q'*len(a), *a)

def uints(raw):
    u.require(type(raw) is bytes and len(raw)%8==0,'SCHED_ALIGNMENT')
    return struct.unpack('<'+'Q'*(len(raw)//8),raw)

def computed(raw):return {'status':'COMPUTED','output_hex':raw.hex()}

def reference(raw):
    # Separate set/list algorithm, not a transcription of the HLIR bitmask folds.
    try:
        u.require(type(raw) is bytes and 24<=len(raw)<=544 and raw[:8]==MAGIC,'HEADER')
        a=uints(raw);mode,n=a[1:3];u.require(n<=CAP and mode in (0,1),'MODE_COUNT')
        if mode==0:
            u.require(len(a)==3+n,'LENGTH');deps=[]
            for i,bits in enumerate(a[3:]):
                u.require(bits.bit_length()<=n and not bits&(1<<i),'DEPENDENCY')
                deps.append({j for j in range(n) if bits&(1<<j)})
            done=[];remaining=set(range(n))
            while remaining:
                ready=sorted(i for i in remaining if deps[i]<=set(done));u.require(ready,'CYCLE')
                done.extend(ready);remaining.difference_update(ready)
            return computed(words(*done))
        u.require(len(a)==4+n and a[3]<5 and all(1<=s<=5 for s in a[4:]),'GATE')
        blocked=[i for i,s in enumerate(a[4:]) if s!=1]
        decision=4 if blocked else (1 if a[3]<2 else 2 if a[3]<4 else 3)
        return computed(words(decision,sum(1<<i for i in blocked)))
    except (ValueError,TypeError,struct.error):
        return {'status':'REFUSED','reason':'REQUIRE'} if isinstance(raw,bytes) and len(raw)<=544 else {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}

def order_request(nodes):
    u.require(type(nodes) is list and len(nodes)<=CAP,'SCHED_NODE_LIMIT')
    ids=[n['id'] for n in nodes];u.require(all(type(i) is str and i for i in ids) and len(ids)==len(set(ids)),'SCHED_NODE_ID')
    ordered=sorted(nodes,key=lambda n:n['id']);ix={n['id']:i for i,n in enumerate(ordered)};masks=[]
    for n in ordered:
        ds=n['depends_on'];u.require(type(ds) is list and len(ds)==len(set(ds)) and set(ds)<=set(ix) and n['id'] not in ds,'SCHED_DEPENDENCY')
        masks.append(sum(1<<ix[d] for d in ds))
    return ordered,MAGIC+words(0,len(ordered),*masks)

def gate_request(node,prior):
    ds=node['depends_on'];u.require(len(ds)<=CAP and all(x in prior for x in ds),'SCHED_DEPENDENCY_NOT_OBSERVED')
    return MAGIC+words(1,len(ds),EFFECTS.get(node['effect'],4),*(STATES[prior[x]['status']] for x in ds))

def decoded(result):
    u.require(result['status']=='COMPUTED','SCHED_KERNEL_HELD:'+str(result))
    return uints(bytes.fromhex(result['output_hex']))

def gate(node,prior,kernel):
    raw=gate_request(node,prior);v=kernel(raw);code,bits=decoded(v)
    u.require(code in DECISIONS and bits.bit_length()<=len(node['depends_on']),'SCHED_GATE_OUTPUT')
    return raw,v,code,[x for i,x in enumerate(node['depends_on']) if bits&(1<<i)]

def order(nodes,kernel):
    ns,raw=order_request(nodes);v=kernel(raw);indices=decoded(v)
    u.require(sorted(indices)==list(range(len(ns))),'SCHED_ORDER_OUTPUT')
    return raw,v,[ns[i] for i in indices]

class Interpreted:
    """Both actual pinned source and checked-IR interpreters, no process launch."""
    def __init__(self):
        from mcct_general2 import frontend,source_oracle,reference
        raw=SOURCE.read_bytes();self.image=frontend.link([frontend.compile_module(raw)],CONFIG)
        self.program=source_oracle.check_sources([raw],CONFIG)
        self.source=source_oracle;self.ir=reference;self.calls=0
    def observations(self,raw):
        return {'python_oracle':reference(raw),'source_interpreter':self.source.execute(self.program,raw),'checked_ir':self.ir.evaluate(self.image,raw)}
    def __call__(self,raw):
        obs=self.observations(raw);self.calls+=1
        u.require(all(v==obs['python_oracle'] for v in obs.values()),'SCHED_INTERPRETED_DISAGREEMENT:'+str(obs)[:300]);return obs['source_interpreter']

class Native:
    """Actual newly built executable, with separate Python expected result."""
    def __init__(self,path):self.path=Path(path);self.calls=0
    def __call__(self,raw):
        from mcct_general3 import direct
        v=direct.run(self.path,raw,'rec_ru');self.calls+=1
        u.require(v==reference(raw),'SCHED_NATIVE_DISAGREEMENT:'+str(v));return v

def build(distribution,out):
    """Explicit caller-authorized builder: fresh direct seed, native reconstruction, scheduler compilation."""
    import subprocess,sys
    from mcct_boot4r4 import campaign as b4
    from mcct_boot4r5 import campaign as b5
    from mcct_general3 import direct
    from mcct_general2 import native
    mcct=Path(distribution)/'constituents/MCCT';out=Path(out);out.mkdir(parents=True,exist_ok=False)
    inter=Interpreted();b4.build_seed(out/'seed',False)
    p=subprocess.run(['sh',str(mcct/'tools/hlir-native-rebuild.sh'),'--authorize-fixture-execution',str(out/'seed'),str(out/'generation')],cwd=mcct,capture_output=True,timeout=180)
    u.require(p.returncode==0,'FRESH_COMPILER_REBUILD:'+p.stderr.decode(errors='replace')[-1000:]);(out/'rebuild.log').write_bytes(p.stdout+p.stderr)
    expected,ret=b5.expect([SOURCE.read_bytes()],CONFIG)
    elf=b5.compile_actual(out/'generation',[SOURCE.read_bytes()],CONFIG,expected)
    b4.binary(out/'scheduler.elf',elf)
    paths={'reconstructed':out/'scheduler.elf','direct':direct.write(inter.image,out/'direct')}
    for compiler in ('gcc','clang'):paths[compiler]=native.build(inter.image,out/compiler,compiler)
    fixed={n:u.identity((out/'generation'/(n+'.elf')).read_bytes()) for n in ('object','link','backend')}
    expected_fixed=u.decode((mcct/'spec/maturity4r5-abi.json').read_bytes())['expected_fixed_points']
    u.require(fixed==expected_fixed,'COMPILER_FIXED_POINTS')
    return paths,{'source':u.identity(SOURCE.read_bytes()),'compiler_fixed_points':fixed,'image_root':inter.image['image_root'],'native_images':{k:u.identity(p.read_bytes()) for k,p in paths.items()},'object':u.identity(expected[0][0]),'linked':u.identity(expected[2]),'request':u.identity(expected[3]),'authority_effect':'NONE'}
