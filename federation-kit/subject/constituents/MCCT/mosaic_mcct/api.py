"""Unified CLI/ABI. Local computational profile; optional native adapters are explicit."""
from collections import OrderedDict
from copy import deepcopy
from pathlib import Path
import json
from mcct_common import ROOT,digest,sha,need,read
from mcct.model import evaluate,check_inputs,canonical,root
from mcct_d.hlir import parse,render
from mcct_g.lower import PROFILES
from mcct_g.machine import instructions,execute
from mcct_g.elf import build
from mcct_h.lower import lower,VARIANTS
from mcct_h.rsc import select,POLICIES
BOUNDARY={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED'}

def backend_fingerprint():
    return root({p:sha(ROOT/p) for p in ('mcct/model.py','mcct_d/hlir.py','mcct_g/lower.py','mcct_h/lower.py','mcct_g/machine.py','mcct_g/elf.py')})

def _copy_metadata(plan,alloc):
    # Parent plan rows have scalar offset/op and mutable argument lists.
    # Allocation records contain scalar values and immutable pattern tuples.
    # Fall back to deepcopy if a future backend adds other mutable fields.
    def leaf(v):return type(v) in (str,int,bool,type(None)) or type(v) is tuple and all(type(a) in (str,int,bool,type(None)) for a in v)
    if all(set(r)=={'offset','op','args'} and all(leaf(v) for v in r['args']) for r in plan) and all(all(leaf(v) for v in r.values()) for r in alloc):
        return ([{**r,'args':list(r['args'])} for r in plan],[dict(r) for r in alloc])
    return deepcopy((plan,alloc))

class LoweringCache:
    """Process-local bounded LRU; never caches semantic or authority decisions."""
    def __init__(self,capacity=64):
        need(type(capacity) is int and 1<=capacity<=256,'CACHE_CAPACITY');self.capacity=capacity;self.fingerprint=backend_fingerprint();self._data=OrderedDict();self.hits=self.misses=self.evictions=0
    def lower(self,g,target,variant):
        key=(self.fingerprint,canonical(g),target,variant)
        if key in self._data:
            self.hits+=1;self._data.move_to_end(key);code,meta=self._data[key];plan,alloc=_copy_metadata(*meta);return code,plan,alloc
        self.misses+=1;code,plan,alloc=lower(g,target,variant);meta=_copy_metadata(plan,alloc);self._data[key]=(code,meta)
        if len(self._data)>self.capacity:self._data.popitem(last=False);self.evictions+=1
        return code,plan,alloc
    def stats(self):return {'hits':self.hits,'misses':self.misses,'evictions':self.evictions,'entries':len(self._data),'capacity':self.capacity,'backend_fingerprint':self.fingerprint}

def compile_hlir(raw,target,variant='BASELINE',values=None,cache=None):
    d=parse(raw);g=d['graph'];need(target in PROFILES and variant in VARIANTS,'TARGET_VARIANT');x,m,march,abi=PROFILES[target];code,plan,alloc=(cache.lower(g,target,variant) if cache else lower(g,target,variant));need(instructions(code,x,m)==plan,'DECODE_PLAN');obj,_,_=build([('mcct_entry',code)],x,m);witness=None
    if values is not None:
        check_inputs(g,values);witness=execute(code,x,m,[values[k] for k in g['inputs']]);need(witness['outcome']==evaluate(g,values),'ORACLE_DIVERGENCE')
    return {'code':code,'object':obj,'receipt':{'schema':'mosaic.mcct.k.direct.v1','declaration_root':d['declaration_root'],'graph_root':d['graph_root'],'profile':target,'variant':variant,'abi':abi,'code_sha256':digest(code),'object_sha256':digest(obj),'code_bytes':len(code),'instruction_plan':plan,'allocation':alloc,'witness':witness,**BOUNDARY}}

def measure(g,code,target,training):
    x,m,_,_=PROFILES[target];total=maximum=0;observations=[]
    for vals in training:
        check_inputs(g,vals);r=execute(code,x,m,[vals[k] for k in g['inputs']]);need(r['outcome']==evaluate(g,vals),'EXECUTION_DIVERGENCE');total+=r['steps'];maximum=max(maximum,r['steps']);observations.append([vals,r['outcome'],r['steps']])
    return {'calls':len(training),'steps':total,'max_steps':maximum,'transcript_root':root(observations)}

def select_hlir(raw,target,training,policy,cache=None):
    d=parse(raw);g=d['graph'];need(target in PROFILES and policy in POLICIES and type(training) is list and 0<len(training)<=512,'SELECTION_PROFILE');need(len({canonical(v) for v in training})==len(training),'DUPLICATE_TRAINING');rows=[];objects={}
    for i,v in enumerate(VARIANTS):
        o=compile_hlir(raw,target,v,cache=cache);objects[v]=o;met=measure(g,o['code'],target,training);rows.append({'choice':v,'symbol':'mcct_entry','variant':v,'graph_root':d['graph_root'],'semantic_gate':True,'query_sha256':None,'local_witness':True,'code_sha256':digest(o['code']),'train':met,'metrics':{'BYTES':len(o['code']),'TRAIN_STEPS':met['steps'],'MAX_TRAIN_STEPS':met['max_steps'],'REVISION_PENALTY':i}})
    s=select(read(ROOT/'contracts/realization-space.json'),{'source_root':d['graph_root']},target,policy,rows);o=objects[s['selected']];o['receipt']['selection']=s;return o

def discover():
    return {'version':'0.11.0a1','operations':['discover','parse','evaluate','emit','compile','select','prove','lift','workloads','hlir2-parse','hlir2-run','hlir2-compose','hlir2-emit-llvm','hlir2-compile-ucl','hlir2-compile-direct','hlir2-emit-executable','hlir2-compile-portable','hlir2-emit-upper-app','hlir2-effect-plan','bootstrap-emit','bootstrap-plan','bootstrap-pack','sh1-parse','sh1-run','sh1-emit','sh1-compose','sh2-seed','sh2-reference-trace','sh3-seed','substrate1-inventory','substrate1-pack','substrate1-decode','substrate2-inventory','substrate2-pack','substrate2-decode','substrate3-inventory','substrate3-plan','substrate3-preflight','substrate3-replay'],'selfhost_profile':'mcct.hlir.selfhost.arena.v1','native_selfhost_profile':'mcct.hlir.selfhost.arena.sh2.v1','structured_profile':'mcct.hlir.structured.pure.v1','portable_structured_targets':['x86_64_sysv','aarch64_aapcs64'],'targets':list(PROFILES),'variants':list(VARIANTS),'policies':list(POLICIES),'emit_formats':['llvm','gimple','mlir','ucl'],'optional_dependencies':['UCM','CGRE_CORE','JNANA_STAGE_D','UGK','Z3','JAX/MLIR','GCC','Clang','Node'],**BOUNDARY}

def emit(raw,kind,ucm_root=None):
    d=parse(raw)
    if kind=='llvm':
        from mcct_d.llvm import emit as f
        return f([d])
    if kind=='gimple':
        from mcct_f.gimple import emit as f
        return f([('mcct_'+d['computation'],d['graph'])])
    if kind=='mlir':
        from mcct_j.mlir_bridge import compile_mlir
        return compile_mlir([('mcct_'+d['computation'],d['graph'])])
    if kind=='ucl':
        from mcct_d.ucl import lower as f
        need(ucm_root is not None,'PINNED_UCM_REQUIRED');return f([d],read(Path(ucm_root)/'fixtures/factorial.ucl.json'))
    raise ValueError('FORMAT')

# Explicitly separate new typed-arena profile; no reinterpretation of inherited HLIR.
def selfhost_parse(raw):
    from .selfhost.model import parse
    return parse(raw)
def selfhost_run(raw,data):
    from .selfhost.model import evaluate
    return evaluate(raw,data)
def selfhost_emit(raw):
    from .selfhost.native import build
    return build(raw)
def selfhost_compose(raw,private,work):
    from .dependencies import bind
    from .selfhost.governance import compile_obligations
    bind(private,work,('UCM',));p=selfhost_parse(raw);b=selfhost_emit(raw)
    return compile_obligations([{'module':p['ir']['module'],'ir_root':p['ir_root'],'source_sha256':p['source_sha256'],'elf_sha256':b['receipt']['elf_sha256'],'regions':p['ir']['regions'],'functions':{n:root(f) for n,f in p['ir']['functions'].items()}}])


def selfhost2_seed():
    from .selfhost2.api import seed
    return seed()
def selfhost2_inspect_reference(raw):
    from .selfhost2.api import inspect_reference
    return inspect_reference(raw)


def selfhost3_seed(variant):
    from .selfhost3.api import seed
    return seed(variant)
