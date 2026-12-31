#!/usr/bin/env python3
"""Mechanically render native receipt candidates from exact inherited HLIR authoring sources."""
import ast,importlib.util,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];F=R/'fixtures/maturity2'
s=importlib.util.spec_from_file_location('authoring',R/'tools/sh2-authoring.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def splice(a,b):
    def split(s):
        i=s.index('\ndef ');return s[:i],s[i:]
    x,y=split(a);z,w=split(b);return x+'\n'+z+'\n'+y+w
constants={}
for line in (R/'tools/render-substrate1.py').read_text().splitlines():
    if line.startswith(('K=','H=')):
        k,v=line.split('=',1);constants[k]=ast.literal_eval(v.removesuffix('.split()')).split()
hashsrc=(R/'fixtures/substrate1/sha256-common.authoring').read_text().replace('    pass\n    return 0','\n'.join('    hashmem.'+k+'['+str(i)+']='+str(int(v,16)) for k,vs in [('k',constants['K']),('h',constants['H'])] for i,v in enumerate(vs))+'\n    return 0',1)
common=(R/'fixtures/substrate2/common.authoring').read_text()
canon=(R/'fixtures/substrate2/canonical.authoring').read_text().replace("'mode','depth'","'mode','depth','newline'").replace('    state.mode=octet()\n    require(state.mode<2)','    state.newline=octet()\n    require(state.newline<2)\n    state.mode=0').replace('    return wire.outpos','    if state.newline==1:\n        emitbyte(10)\n    sha_range(0,wire.outpos)\n    i=0\n    while i<32:\n        emitbyte(hashbyte(i))\n        i+=1\n    return wire.outpos')
fused=splice(splice(common,hashsrc.replace('u64(input.byte[i])','u64(output.byte[i])').replace('start<=length()','start<=wire.outpos').replace('size<=length()-start','size<=wire.outpos-start')),canon)
# A bounded SHA-256 compression step. The state is eight big-endian 32-bit words.
# The caller supplies complete blocks and standard final padding (never a root assertion).
stream=hashsrc.replace('    init()\n    total=((size+72)//64)*64','    init()\n    require(start==32 and size%64==0 and size>0)\n    k=0\n    while k<8:\n        j=0\n        v=0\n        while j<4:\n            v=(v<<8)|byte(k*4+j)\n            j+=1\n        hashmem.h[k]=v\n        k+=1\n    total=size')+'''\ndef main():
    require(length()>32)
    sha_range(32,length()-32)
    i=0
    while i<32:
        output.byte[i]=u8(hashbyte(i))
        i+=1
    return 32
'''
for name,src,ins,outs in [('receipt_commit',fused,131072,262144),('sha_blocks',stream,65600,32),('linkage',(F/'linkage.authoring').read_text(),131072,8)]:
    raw=m.emit(src).replace('(module native_compiler',f'(module t2_{name}',1).replace('(input 65536) (output 262144)',f'(input {ins}) (output {outs})',1)
    p=F/(name+'.hlir')
    if '--check' in sys.argv:assert p.read_text()==raw,name
    else:p.write_text(raw)
