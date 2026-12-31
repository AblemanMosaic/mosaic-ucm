"""Native portable semantic-to-action profile over fresh checked linked objects.
The native lowerer is source-authored HLIR; this module handles opaque framing and
reference expectations, not instruction selection. Foreign object admission held.
"""
from pathlib import Path
from mcct_boot4r3 import model as objects
from mcct_boot4r4 import model as boot
from mcct_general2 import frontend as f,source_oracle as oracle
from mcct_portable5 import campaign as prior
from mcct_portable6 import plan
from mcct_portable7 import actions
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'fixtures/maturity5r7'
TARGETS=('aarch64','riscv64')
MAGICS={'aarch64':b'MCCTGEN1','riscv64':b'MCCTGEN2'}
CONFIG={**boot.CONFIG,'entry':['pdriver','main']}

def sources():return [p.read_bytes() for p in sorted(DIR.glob('*.hlir'))]
def make():
    ss=sources();return f.link([f.compile_module(s) for s in ss],CONFIG),oracle.check_sources(ss,CONFIG)
def request(linked,config,target):
    return MAGICS[target]+boot.request(linked,config)[8:]
def expected_request(ss,cfg,target):
    objs=[objects.raw(objects.object_reference(s)) for s in ss]
    frame=objects.frame(objs,cfg['entry']);v=objects.link_reference(frame)
    if v['status']!='COMPUTED':raise ValueError('SOURCE_LINK_HELD')
    return request(objects.raw(v),cfg,target)
def programs():
    p=boot.programs();ss,cfg,_=prior.specimen();p['specimen']=(ss,cfg)
    p['encoder']=([actions.SOURCE.read_bytes()],actions.CONFIG)
    p['finalizer']=([plan.SOURCE.read_bytes()],plan.CONFIG)
    p['portable_lowerer']=(sources(),CONFIG)
    return p

def controls():
    # Ordinary transport controls only; no foreign-code execution.
    ss,cfg,_=prior.specimen();v=expected_request(ss,cfg,'aarch64')
    return {'empty':b'','unsupported-target':b'MCCTGEN3'+v[8:],'input-limit':bytes(524289)}
