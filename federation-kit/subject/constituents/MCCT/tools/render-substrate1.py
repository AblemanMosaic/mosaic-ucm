#!/usr/bin/env python3
"""Development-only source renderer. The resulting .hlir files are authoritative inputs."""
import importlib.util
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location('sh2authoring',root/'tools/sh2-authoring.py');mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
f=root/'fixtures/substrate1'
K='428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5 d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174 e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da 983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967 27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85 a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070 19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3 748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2'.split()
H='6a09e667 bb67ae85 3c6ef372 a54ff53a 510e527f 9b05688c 1f83d9ab 5be0cd19'.split()
common=(f/'sha256-common.authoring').read_text();common=common.replace('    pass\n    return 0', '\n'.join('    hashmem.'+key+'['+str(i)+']='+str(int(v,16)) for key,vals in [('k',K),('h',H)] for i,v in enumerate(vals))+'\n    return 0',1)
ops='PUSH LOAD STORE ADD SUB MUL DIV MOD EQ LT AND OR NOT DUP DROP JZ JMP HALT'.split()
vm=(f/'ucl-vm.authoring').read_text().replace('    # OPCODE_MAP','\n'.join(f'    if v=={name!r} and n=={len(name)}:\n        op={i}' for i,name in enumerate(ops)))
a,b=vm.split('\ndef take():',1)
for name,src,output in [('sha256',common+(f/'sha256-main.authoring').read_text(),32),('ucl_native_i64',a+'\n'+common+'\ndef take():'+b,49)]:
    result=mod.emit(src).replace('(module native_compiler','(module '+name,1).replace('(input 65536) (output 262144)',f'(input 131072) (output {output})',1)
    path=f/(name+'.hlir')
    if '--check' in sys.argv: assert path.read_text()==result,name
    else: path.write_text(result)
