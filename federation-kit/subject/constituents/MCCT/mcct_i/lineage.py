"""Bounded artifact lineage; never equate ET_REL region with loaded runtime bytes."""
from mcct_common import read,sha,need
import subprocess

def region_rows(obj,regs=None):
    from mcct_c.elf import inspect
    from mcct_c.observe import parse_symbols
    p=subprocess.run(['readelf','-sW',str(obj)],capture_output=True,check=True,text=True,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'});sy,und=parse_symbols(p.stdout)
    if regs is not None:need(set(sy)==set(regs['regions']),'SYMBOL_COVERAGE')
    obs=inspect(obj,sy)
    if regs is not None:need(obs==regs,'ELF_WITNESS_DRIFT')
    raw=obj.read_bytes();return obs,{k:raw[r['file_offset']:r['file_offset']+r['size_bytes']] for k,r in obs['regions'].items()},und

