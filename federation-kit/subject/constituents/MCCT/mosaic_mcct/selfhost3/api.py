"""Explicit emission only. No execution, adoption or admission authority."""
from mcct_common import ROOT,digest,need
from ..selfhost.native import build
from .fixtures import BASELINE,CANDIDATE
VARIANTS={'baseline':BASELINE,'compact':CANDIDATE,'prefix_eager':ROOT/'fixtures/selfhost3/prefix_eager.hlir','prefix_scan':ROOT/'fixtures/selfhost3/prefix_scan.hlir'}

def seed(variant):
    need(variant in VARIANTS,'SH3_VARIANT');raw=VARIANTS[variant].read_bytes();b=build(raw)
    return {'source':raw,'elf':b['elf'],'code':b['code'],'receipt':{**b['receipt'],'schema':'mosaic.mcct.sh3.seed.v1','variant':variant,'source_sha256':digest(raw),'seed_kind':'PYTHON_STAGE_ZERO','execution_authority':'NONE','scope':'SINGLE_MODULE_X86_64_BOUNDED_ARENA','standing':'INFORMATION_ONLY','authority_effect':'NONE'}}
