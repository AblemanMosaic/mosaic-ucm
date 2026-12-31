"""Stage-zero construction only; invoking generated compiler is a separate action."""
from mcct_common import ROOT,digest
from ..selfhost.native import build
from .trace import reference_trace,decode_trace

def seed():
    raw=(ROOT/'fixtures/selfhost2/native_compiler.hlir').read_bytes();b=build(raw)
    return {'source':raw,'elf':b['elf'],'code':b['code'],'receipt':{**b['receipt'],'schema':'mosaic.mcct.selfhost.sh2.seed.v1','seed_kind':'PYTHON_STAGE_ZERO','native_compiler_input':'ACTUAL_HLIR_SOURCE_BYTES','native_profile':'SINGLE_MODULE_X86_64_BOUNDED_ARENA','execution_authority':'NONE'}}

def inspect_reference(raw):
    b=reference_trace(raw)
    return {'typed':b,'receipt':{'schema':'mosaic.mcct.selfhost.sh2.typed-reference.v1','source_sha256':digest(raw),'typed_sha256':digest(b),'typed_nodes':len(decode_trace(b)),'producer':'PYTHON_REFERENCE_NOT_NATIVE_COMPILER','canonical_mcir_ceir':'HELD','standing':'INFORMATION_ONLY','authority_effect':'NONE'}}
