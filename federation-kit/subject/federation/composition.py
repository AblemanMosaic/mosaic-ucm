"""Turn 8: closed, source-qualified composition and byte-accounting kernel.
Measurements and identities are projected by the trusted adapter. Neither route
permission nor a matched observation is a capability grant or proof discharge.
"""
from pathlib import Path
import struct
import ucm02 as u
import scheduler as s
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'fixtures/native/composition.hlir'
ABI=u.spec('composition-abi.json')
MAGIC=b'UCM02CP1'
CONFIG={'entry':['contract','main'],'limits':dict(fuel=20_000_000,heap_cells=256,allocations=64,call_depth=32,loop_limit=64,input_max=96)}
ROUTES={r['operation']:r for r in ABI['routes']}
CODES={r['code']:r for r in ABI['routes']}
BITS={k:1<<i for i,k in enumerate(ABI['projection_bits'])}
ADDRESSES={p['key']:p['address'] for p in u.spec('jurisdictions.json')['projections']}
assert set(BITS)==set(ADDRESSES)

def frame(*words):return MAGIC+s.words(*words)
def reply(code,a=0,b=0):return s.computed(s.words(code,a,b))
def reference(raw):
    try:
        u.require(type(raw) is bytes and 16<=len(raw)<=96 and raw[:8]==MAGIC,'COMPOSITION_HEADER')
        _,mode,*v=s.uints(raw)
        if mode==0:
            u.require(len(v)==9,'ROUTE_LENGTH')
            route,effect,mask,target,criterion,il,ol,seconds,size=v
            r=CODES.get(route)
            if not r or effect!=r['effect'] or criterion!=r['criterion_code'] or not seconds:return reply(3)
            if r['projection_mask'] is None:
                if mask not in BITS.values() or target!=mask:return reply(3)
            elif mask!=r['projection_mask'] or target:return reply(3)
            return reply(4 if size>il else 2 if effect>=2 else 1)
        if mode==1:
            u.require(len(v)==4 and v[2] in (0,1),'CHARGE_LENGTH_OR_KIND');il,ol,kind,amount=v
            left=[il,ol]
            if amount>left[kind]:return reply(4,*left)
            left[kind]-=amount;return reply(1,*left)
        if mode==2:
            u.require(len(v)==10,'OBSERVATION_LENGTH');return reply(1 if v[:5]==v[5:] else 5)
        if mode==3:
            u.require(len(v)==2,'CEILING_LENGTH');return reply(1 if v[0]<=v[1] else 4)
        raise ValueError('MODE')
    except (ValueError,TypeError,struct.error):
        return {'status':'REFUSED','reason':'REQUIRE'} if isinstance(raw,bytes) and len(raw)<=96 else {'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'}

def uint(v):
    u.require(type(v) is int and 0<=v<2**64,'COMPOSITION_UINT64');return v

def route_request(n):
    q=n['request'];operation=n['operation'];key=operation+':'+q.get('command','') if operation=='cco.query' else operation
    r=ROUTES.get(key,{});p=n['projections'];u.require(type(p) is dict and all(k in ADDRESSES and v==ADDRESSES[k] for k,v in p.items()),'PROJECTION_ADDRESS_NOT_BOUND')
    target=BITS.get(q.get('target'),0) if key=='cco.query:project' else 0
    raw=u.canonical(q);u.require(n['subject']==u.identity(raw),'REQUEST_SUBJECT_NOT_BOUND')
    o=n['obligation'];criterion=0
    effect=s.EFFECTS.get(n['effect'],4)
    if o.get('criterion')=='EXACT_TYPED_MATCH' and 'expected' in o:
        criterion=(2 if o['expected']=={'external':'REQUIRED'} else 0) if effect in (2,3) else 1
    limits=n['budget']
    return frame(0,r.get('code',0),effect,sum(BITS[k] for k in p),target,criterion,uint(limits['input_bytes_max']),uint(limits['output_bytes_max']),uint(limits['timeout_seconds']),len(raw))

def identity_words(v):
    i=u.identity(u.canonical(v));return (i['bytes'],*struct.unpack('<4Q',bytes.fromhex(i['sha256'])))
def match_request(expected,actual):return frame(2,*identity_words(expected),*identity_words(actual))

class Interpreted:
    def __init__(self):
        from mcct_general2 import frontend,source_oracle,reference as ir
        raw=SOURCE.read_bytes();self.image=frontend.link([frontend.compile_module(raw)],CONFIG);self.program=source_oracle.check_sources([raw],CONFIG);self.source=source_oracle;self.ir=ir;self.calls=0
    def observations(self,raw):return {'python_oracle':reference(raw),'source_interpreter':self.source.execute(self.program,raw),'checked_ir':self.ir.evaluate(self.image,raw)}
    def __call__(self,raw):
        obs=self.observations(raw);self.calls+=1;u.require(all(v==obs['python_oracle'] for v in obs.values()),'COMPOSITION_INTERPRETED_DISAGREEMENT:'+str(obs)[:500]);return obs['source_interpreter']

class Native:
    def __init__(self,path):self.path=Path(path);self.calls=0
    def __call__(self,raw):
        from mcct_general3 import direct
        v=direct.run(self.path,raw,'rec_ru');self.calls+=1;u.require(v==reference(raw),'COMPOSITION_NATIVE_DISAGREEMENT:'+str(v));return v

def checked(kernel,raw):
    r=kernel(raw);v=s.decoded(r);u.require(len(v)==3,'COMPOSITION_RESPONSE_SHAPE');return v,r

class Ledger:
    """Commit a charge only when the shared kernel admits it. No wraparound."""
    def __init__(self,limits,kernel,trace=None):self.left=(uint(limits['input_bytes_max']),uint(limits['output_bytes_max']));self.kernel=kernel;self.trace=trace
    def charge(self,kind,amount,label):
        raw=frame(1,*self.left,uint(kind),uint(amount));v,r=checked(self.kernel,raw)
        if self.trace is not None:self.trace.append({'operation':'charge','label':label,'request_hex':raw.hex(),'response':r})
        u.require(v[0]==1,'PROVIDER_INPUT_BYTES_LIMIT' if kind==0 else 'RESPONSE_BYTES_LIMIT');self.left=v[1:];return self.left

def provenance(inter):return {'source':u.identity(SOURCE.read_bytes()),'image_root':inter.image['image_root'],'config':CONFIG,'authority_effect':'NONE'}

def build(generation,out):
    from mcct_boot4r4 import campaign as b4
    from mcct_boot4r5 import campaign as b5
    from mcct_general3 import direct
    from mcct_general2 import native
    out=Path(out);out.mkdir(parents=True,exist_ok=False);inter=Interpreted();expected,_=b5.expect([SOURCE.read_bytes()],CONFIG)
    elf=b5.compile_actual(Path(generation),[SOURCE.read_bytes()],CONFIG,expected);b4.binary(out/'composition.elf',elf)
    paths={'reconstructed':out/'composition.elf','direct':direct.write(inter.image,out/'direct')}
    for compiler in ('gcc','clang'):paths[compiler]=native.build(inter.image,out/compiler,compiler)
    return paths,{**provenance(inter),'native_images':{k:u.identity(p.read_bytes()) for k,p in paths.items()},'object':u.identity(expected[0][0]),'linked':u.identity(expected[2]),'request':u.identity(expected[3])}
