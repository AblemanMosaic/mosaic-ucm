"""Separate raw-source-to-C seed; deliberately no hosted compiler IR imports.
Uses the existing independently implemented source oracle for static judgments.
No existing C emitter, direct emitter, encoder or runtime is used to build C.
"""
from pathlib import Path
import subprocess, shutil, json, os
from mcct_general2 import source_oracle as semantics

ROOT = Path(__file__).resolve().parents[1]
KEYS = ('fuel','heap_cells','allocations','call_depth','loop_limit','input_max')
# Explicit closure inventory, independently transported. No hidden typed image.
STAGES = {
    'object': (('maturity4r1/scan.hlir','maturity4r1/decl.hlir','maturity4r2/sem.hlir','maturity4r3/obj.hlir'), 'obj', (1000000000,3000000,64,128,524288,65536)),
    'link': (('maturity4r3/linker.hlir',), 'linker', (1000000000,1000000,8192,128,524288,524288)),
    'backend': (tuple('maturity4r4/'+n+'.hlir' for n in ('compiler','emit','lower','rtlib','wire')), 'compiler', (1000000000,4000000,64,128,524288,524288)),
}

def source_set(stage):
    paths, entry, bounds = STAGES[stage]
    return [(ROOT/'fixtures'/p).read_bytes() for p in paths], {'entry':[entry,'main'], 'limits':dict(zip(KEYS,bounds)), 'resource_envelope':'mcct.general.resources.journal.v1'}

# Separate runtime: one host allocation per language allocation; no historical
# mapping layout, stack template, helper machine bytes or C runtime is reused.
# Numeric handles are opaque; resource counters implement the language contract.
RUNTIME = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef uint64_t word;
typedef struct { word *cells; word size; } block;
static block blocks[ALLOCATIONS+1];
static word reserved, allocated, active, remaining=FUEL;
static unsigned char bytes_in[INPUT_MAX+1];
static size_t bytes_read;
static _Noreturn void halt(int code) { exit(code); }
static inline void consume(void) { if (remaining==0) halt(2); --remaining; }
static inline void enter_call(void) { if (active==CALL_DEPTH) halt(3); ++active; }
static inline void exit_call(void) { --active; }
static inline void bound_loop(word n) { if(n>LOOP_LIMIT) halt(4); }
static word reserve(word n) {
    if(n>HEAP_CELLS-reserved) halt(5);
    if(allocated==ALLOCATIONS) halt(6);
    word *p = calloc(n ? (size_t)n : 1, sizeof(word));
    if (!p) halt(13);
    ++allocated; blocks[allocated]=(block){p,n}; reserved+=n;
    return allocated;
}
static block *resolve(word h) { if(!h || h>allocated) halt(14); return &blocks[h]; }
static word extent(word h) { return resolve(h)->size; }
static word *at(word h, word i) { block *b=resolve(h); if(i>=b->size) halt(9); return b->cells+i; }
static word get_cell(word h, word i) { return *at(h,i); }
static word put_cell(word h, word i, word v) { *at(h,i)=v; return v; }
static word get_byte(word i) { if(i>=bytes_read) halt(10); return bytes_in[i]; }
static word shift_word(word x,word n,int left) { if(n>=64) halt(8); return left ? x<<n : x>>n; }
static void publish(const unsigned char *p, size_t n) {
    if(n && fwrite(p,1,n,stdout)!=n) halt(13);
    if(fflush(stdout)) halt(13);
}
'''

class SourceLowering:
    """Translate source expressions using explicit sequencing, not C argument order."""
    def __init__(self,symbols):
        self.symbols=symbols; self.serial=0; self.lines=[]; self.indent=1
    def line(self,s): self.lines.append('  '*self.indent+s)
    def var(self,expr=None):
        self.serial+=1; n='v'+str(self.serial)
        self.line('word '+n+(' = '+expr if expr is not None else '')+';'); return n
    def begin(self,s): self.line(s+' {');self.indent+=1
    def end(self): self.indent-=1;self.line('}')
    def expression(self,x,env):
        self.line('consume();')
        if isinstance(x,str):
            if x in ('true','false'):return self.var(str(int(x=='true')))
            return self.var(env[x])
        op,*a=x
        def v(i):return self.expression(a[i],env)
        if op=='u64':return self.var('UINT64_C('+str(semantics.natural(a[0]))+')')
        if op=='let':
            t=v(1);self.line(f"(void){t};");return self.expression(a[2],{**env,a[0]:t})
        if op=='if':
            test=v(0);out=self.var();self.begin('if ('+test+')');r=v(1);self.line(f'{out} = {r};');self.end();self.begin('else');r=v(2);self.line(f'{out} = {r};');self.end();return out
        if op=='require':
            t=v(0);self.line(f'if (!{t}) halt(7);');return v(1)
        if op=='fold':
            n=v(2);self.line(f'bound_loop({n});');acc=v(3);i=self.var('0');self.begin(f'while ({i} < {n})');r=self.expression(a[4],{**env,a[0]:i,a[1]:acc});self.line(f'{acc} = {r}; ++{i};');self.end();return acc
        if op=='while':
            acc=v(1);i=self.var('0');scope={**env,a[0]:acc};self.begin('for (;;)');test=self.expression(a[2],scope);self.line(f'if (!{test}) break;');self.line(f'if ({i} >= LOOP_LIMIT) halt(4);');r=self.expression(a[3],scope);self.line(f'{acc} = {r}; ++{i};');self.end();return acc
        if op in ('and','or'):
            r=v(0);self.begin('if ('+('!' if op=='or' else '')+r+')');z=v(1);self.line(f'{r} = {z};');self.end();return r
        if op=='call':
            args=[self.expression(y,env) for y in a[2:]];return self.var(self.symbols[a[0],a[1]]+'('+','.join(args)+')')
        if op=='record':
            args=[self.expression(y,env) for y in a[1:]];r=self.var(f'reserve({len(args)})')
            for i,t in enumerate(args):self.line(f'put_cell({r},{i},{t});')
            return r
        if op=='field':return self.var(f'get_cell({v(1)},{semantics.natural(a[0])})')
        args=[self.expression(y,env) for y in a]
        if op=='input_len':return self.var('(word)bytes_read')
        helpers={'alloc':'reserve','length':'extent','load':'get_cell','store':'put_cell','input_byte':'get_byte'}
        if op in helpers:return self.var(helpers[op]+'('+','.join(args)+')')
        if op in ('shl','lshr'):return self.var(f'shift_word({args[0]},{args[1]},{int(op=="shl")})')
        if op=='not':return self.var('!'+args[0])
        operator={'add':'+','sub':'-','mul':'*','band':'&','bor':'|','bxor':'^','lt':'<','eq':'=='}[op]
        return self.var(f'({args[0]}) {operator} ({args[1]})')

def emit(sources,config):
    mods,entry,limits=semantics.check_sources(sources,config)
    functions=[(m,n,f) for m,mod in sorted(mods.items()) for n,f in sorted(mod.funcs.items())]
    symbols={(m,n):f'hl_{i}' for i,(m,n,f) in enumerate(functions)}
    def signature(m,n,f):return 'static word '+symbols[m,n]+'('+(','.join('word p'+str(i) for i in range(len(f.args))) or 'void')+')'
    out=[f'#define {k.upper()} UINT64_C({v})' for k,v in sorted(limits.items())]+[RUNTIME]
    out.extend(signature(m,n,f)+';' for m,n,f in functions)
    for m,n,f in functions:
        e=SourceLowering(symbols);e.line('enter_call();');r=e.expression(f.body,{x:'p'+str(i) for i,(x,_) in enumerate(f.args)});e.line('exit_call();');e.line('return '+r+';')
        out.extend([signature(m,n,f)+' {',*e.lines,'}'])
    out+=['int main(void) {','  bytes_read=fread(bytes_in,1,sizeof bytes_in,stdin);','  if(ferror(stdin)) halt(13);','  if(bytes_read>INPUT_MAX) halt(1);',f'  word result={symbols[entry]}();']
    if mods[entry[0]].funcs[entry[1]].returns=='rec_ru':
        out+=['  word h=get_cell(result,0), n=get_cell(result,1);','  if(n>extent(h)) halt(11);','  unsigned char *stage=malloc(n ? (size_t)n : 1);','  if(!stage) halt(13);','  for(word i=0;i<n;++i) { word c=get_cell(h,i); if(c>255) halt(12); stage[i]=(unsigned char)c; }','  publish(stage,(size_t)n);','  free(stage);']
    else:out+=['  unsigned char stage[8];','  for(unsigned i=0;i<8;++i) stage[i]=(unsigned char)(result>>(8*i));','  publish(stage,8);']
    out+=['  return 0;','}'];return '\n'.join(out)+'\n'

def build(sources,config,output,compiler):
    """Build only; callers must explicitly authorize subsequent fixture execution."""
    if compiler not in ('gcc','clang'):raise ValueError('SEED_TOOL')
    exe=shutil.which(compiler)
    if not exe:raise ValueError('MISSING_'+compiler)
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    (output/'seed.c').write_bytes(emit(sources,config).encode('ascii'))
    args=[exe,'-std=c11','-O1','-Wall','-Wextra','-Werror','-Wno-unused-variable','-Wno-unused-parameter','-Wno-unused-function','seed.c','-o','entry.elf']
    p=subprocess.run(args,cwd=output,capture_output=True,timeout=180,env={**os.environ,'LC_ALL':'C'})
    (output/'build.json').write_text(json.dumps({'argv':args,'returncode':p.returncode,'stdout':p.stdout.decode(errors='replace'),'stderr':p.stderr.decode(errors='replace')},sort_keys=True,indent=2)+'\n')
    if p.returncode:raise ValueError('SEED_BUILD_FAILED:'+str(output))
    return output/'entry.elf'
