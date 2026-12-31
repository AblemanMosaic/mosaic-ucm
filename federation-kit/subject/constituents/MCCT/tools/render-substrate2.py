#!/usr/bin/env python3
"""Development-only shorthand to exact HLIR. Native compiler consumes HLIR only."""
import importlib.util,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];F=R/'fixtures/substrate2'
s=importlib.util.spec_from_file_location('authoring',R/'tools/sh2-authoring.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
common=(F/'common.authoring').read_text()
def splice(a,b):
    # Arena declarations must precede every function; constants defined before functions.
    def split(s):
        i=s.index('\ndef ');return s[:i],s[i:]
    x,y=split(a);z,w=split(b);return x+'\n'+z+'\n'+y+w
# Use SHA authoring constants from the exact parent renderer, not precomputed commitments.
parent=(R/'tools/render-substrate1.py').read_text()
import ast
constants={}
for line in parent.splitlines():
    if line.startswith(('K=','H=')):
        k,v=line.split('=',1);constants[k]=ast.literal_eval(v.removesuffix('.split()')).split()
hashsrc=(R/'fixtures/substrate1/sha256-common.authoring').read_text().replace('    pass\n    return 0','\n'.join('    hashmem.'+key+'['+str(i)+']='+str(int(v,16)) for key,vals in [('k',constants['K']),('h',constants['H'])] for i,v in enumerate(vals))+'\n    return 0',1).replace('u64(input.byte[i])','u64(output.byte[i])').replace('start<=length()','start<=wire.outpos').replace('size<=length()-start','size<=wire.outpos-start')
ops='PUSH LOAD STORE ADD SUB MUL DIV MOD EQ LT AND OR NOT DUP DROP JZ JMP HALT'.split()
for name,body,ins,outs in [('canonical', (F/'canonical.authoring').read_text(),131072,262144),('ucl_lower',(F/'ucl_lower.authoring').read_text().replace('    # OPS','\n'.join(f'    if op=={i}:\n        literal({op!r},{len(op)})\n        return 0' for i,op in enumerate(ops))),131072,262144),('rsc',(F/'rsc.authoring').read_text(),131072,32768),('graph',(F/'graph.authoring').read_text(),131072,32768)]:
    a=splice(common,hashsrc) if name=='ucl_lower' else common
    raw=m.emit(splice(a,body)).replace('(module native_compiler',f'(module ss2_{name}',1).replace('(input 65536) (output 262144)',f'(input {ins}) (output {outs})',1)
    p=F/(name+'.hlir')
    if '--check' in sys.argv:assert p.read_text()==raw,name
    else:p.write_text(raw)
