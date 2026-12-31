"""Source-bound compiler stages and native backend request ABI."""
import struct
from pathlib import Path
from mcct_boot4 import parser, declarations
from mcct_boot4r2 import semantic as sem
from mcct_boot4r3 import model as old
from mcct_general2 import frontend as f, source_oracle as oracle
from mcct_general3 import campaign as r3
from mcct_general4 import journal as r4
from mcct_general5 import journal as r5
ROOT = old.ROOT
FIX = ROOT / 'fixtures/maturity4r4'
BOUND = {**old.BOUND, 'live_effect_grants': 0}
LIMIT_KEYS = ('fuel', 'heap_cells', 'allocations', 'call_depth', 'loop_limit', 'input_max')
CONFIG = {'entry': ['compiler', 'main'], 'resource_envelope': f.JOURNAL_ENVELOPE,
          'limits': dict(fuel=1_000_000_000, heap_cells=4_000_000, allocations=64,
                         call_depth=128, loop_limit=524288, input_max=524288)}
STAGES = ('object', 'link', 'backend')
MAGIC = b'MCCTGEN1'

def sources():
    return [p.read_bytes() for p in sorted(FIX.glob('*.hlir'))]

def programs():
    p = r3.programs()
    p.update({
        'whole_journal': (r4.sources(), r4.CONFIG),
        'reuse_plain': (r5.sources(), r5.config('plain')),
        'reuse_observe': (r5.sources(), r5.config('observe')),
        'scanner': ([parser.source()], parser.CONFIG),
        'declarations': (declarations.sources(), declarations.CONFIG),
        'semantic': (sem.sources(), sem.CONFIG),
        'object': (sem.sources() + [(old.DIR/'obj.hlir').read_bytes()], old.CONFIGS['object']),
        'link': ([(old.DIR/'linker.hlir').read_bytes()], old.CONFIGS['link']),
        'backend': (sources(), CONFIG),
    })
    # Explicit representative coverage of every scalar binary operator, including
    # both short circuit paths; conventional and independent source witnesses.
    src = b'''(module scalar (effects none) (imports) (exports main)
      (fn main (params) (returns u64)
        (body (let a (band (u64 15) (u64 6))
          (let b (bor (bxor a (u64 3)) (u64 8))
           (let c (lshr (shl b (u64 2)) (u64 1))
            (require (and (eq a (u64 6)) (or (not false) false))
             (if (lt c (u64 30)) (mul (sub c (u64 1)) (u64 2)) (u64 0)))))))))'''
    p['scalar_ops'] = ([src], {'entry':['scalar','main'],'limits':dict(fuel=1000,heap_cells=0,allocations=0,call_depth=4,loop_limit=0,input_max=0)})
    return p

def image(name):
    ss,cfg = programs()[name]
    return f.link([f.compile_module(s) for s in ss],cfg)

def request(linked, config):
    f.validate_config(config)
    if not isinstance(linked, bytes) or len(linked)<120 or linked[:8]!=old.LNK:
        raise ValueError('LINKED_INPUT_REQUIRED')
    if linked[48:112] != old.name(config['entry'][0])+old.name(config['entry'][1]):
        raise ValueError('ENTRY_CONFIGURATION_MISMATCH')
    b = MAGIC+struct.pack('<6Q', *(config['limits'][k] for k in LIMIT_KEYS))+linked
    if len(b)>CONFIG['limits']['input_max']:raise ValueError('BACKEND_INPUT_ENVELOPE')
    return b

def roster(supp=None):
    # Fixed inherited ordinary fixtures. No randomized/adversarial campaign.
    cases,_ = r3.roster(None)
    rows = [{'id':x['id'],'program':x['program'],'raw':x['raw'],'expected':x['expected'],
             'source_ir':x['semantics'],'private':False} for x in cases]
    for name, mode in [('whole_journal',None),('reuse_plain','plain'),('reuse_observe','observe')]:
        for c in (r4.roster(supp) if mode is None else r5.roster(supp)):
            rows.append({'id':name+'-'+c['id'],'program':name,'raw':c['raw'],
                         'expected':c['expected'] if mode is None else r5.expected(c['raw'],mode),
                         'source_ir':c['semantic'],'private':c['private']})
    rows.append({'id':'scalar-all','program':'scalar_ops','raw':b'',
                 'expected':{'status':'COMPUTED','value':50},'source_ir':True,'private':False})
    # Compiler application execution cases beyond reconstruction itself.
    sample=old.simple('sample','(let x (u64 2) (add x x))')
    for n,mod in [('scanner',parser),('declarations',declarations),('semantic',sem)]:
        rows.append({'id':n+'-sample','program':n,'raw':sample,'expected':mod.reference(sample),'source_ir':True,'private':False})
    return rows

def program_contract(name,ss,cfg):
    image=f.link([f.compile_module(s) for s in ss],cfg)
    return image,oracle.check_sources(ss,cfg)
