"""New SH3 source fixtures and independently specified output expectations."""
from pathlib import Path
import random
from mcct_common import ROOT
from ..selfhost2.fixtures import sources as parent_sources,cases as parent_cases,invalid_sources
BASELINE=ROOT/'fixtures/selfhost2/native_compiler.hlir'
CANDIDATE=ROOT/'fixtures/selfhost3/native_compiler.hlir'

def sources():
    yield from parent_sources()
    for name in ('prefix_names','ascii_upper_stream','imm_bounds'):
        yield name,(ROOT/'fixtures/selfhost3'/f'{name}.hlir').read_bytes(),'sh3_fresh'

def cases():
    yield from parent_cases()
    for b in (0,1,127,128,255):
        yield 'prefix_names',f'byte:{b}',bytes([b]),0,bytes([(b+3)&255,(b+11)&255,(b+19)&255])
    yield 'prefix_names','missing',b'',10,b''
    for i,v in enumerate((0,2**31,2**32-1,2**32,2**64-1)):
        yield 'imm_bounds',f'constant:{i}',bytes([i]),0,v.to_bytes(8,'little')
    yield 'imm_bounds','missing',b'',10,b''
    rng=random.Random(8032026)
    inputs=[b'',b'AbC\0\xff\n',bytes(range(256)),bytes(range(256))*16]+[bytes(rng.randrange(256) for _ in range(n)) for n in (1,7,8,9,17,31,32,33,127,255,511,1024,4095,4096)]
    for i,b in enumerate(inputs):yield 'ascii_upper_stream',f'stream:{i}',b,0,b.upper()
    yield 'ascii_upper_stream','over-limit',b'a'*4097,2,b''
