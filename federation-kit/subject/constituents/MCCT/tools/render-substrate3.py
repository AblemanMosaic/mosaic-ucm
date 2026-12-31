#!/usr/bin/env python3
"""Development-only rendering of the native evidence fold. The HLIR file is the actual compiler input."""
import ast,importlib.util,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]; F=R/'fixtures/substrate3'
s=importlib.util.spec_from_file_location('authoring',R/'tools/sh2-authoring.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
constants={}
for line in (R/'tools/render-substrate1.py').read_text().splitlines():
    if line.startswith(('K=','H=')):
        k,v=line.split('=',1);constants[k]=ast.literal_eval(v.removesuffix('.split()')).split()
common=(R/'fixtures/substrate1/sha256-common.authoring').read_text().replace('    pass\n    return 0','\n'.join('    hashmem.'+key+'['+str(i)+']='+str(int(v,16)) for key,vals in [('k',constants['K']),('h',constants['H'])] for i,v in enumerate(vals))+'\n    return 0',1).replace('u64(input.byte[i])','scratch.val[i]').replace('start<=length()','start<=capacity(scratch)').replace('size<=length()-start','size<=capacity(scratch)-start')
body=(F/'receipt_fold.authoring').read_text();raw=m.emit("scratch=arena(96,'val')\n"+common+'\n'+body).replace('(module native_compiler','(module ss3_receipt_fold',1).replace('(input 65536) (output 262144)','(input 4096) (output 4096)',1)
p=F/'receipt_fold.hlir'
if '--check' in sys.argv:assert p.read_text()==raw
else:p.write_text(raw)
