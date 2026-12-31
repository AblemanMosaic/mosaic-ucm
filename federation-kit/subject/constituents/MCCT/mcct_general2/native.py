"""Transitional C lowering with real separate native compilation and linking.
Not a direct MCCT machine-code emitter or a self-hosted general compiler.
"""
from pathlib import Path
import json, os, shutil, subprocess, sys
from .frontend import validate_image

HEADER='''#ifndef MCCT_GP_RUNTIME_H
#define MCCT_GP_RUNTIME_H
#include <stdint.h>
void tick(void); void enter(void); void leave(void);
_Noreturn void stop(const char *status, const char *reason);
void loop_check(uint64_t n);
uint64_t allocate(uint64_t n), length(uint64_t r), load(uint64_t r,uint64_t i), store(uint64_t r,uint64_t i,uint64_t v);
uint64_t input_len(void), input_byte(uint64_t i), shift(uint64_t x,uint64_t y,int left);
'''
RUNTIME=r'''
#include "runtime.h"
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
static uint64_t memory[HEAP_CELLS+1], offsets[ALLOCATIONS+2], lengths[ALLOCATIONS+2];
static unsigned char input[INPUT_MAX+1];
static uint64_t used=0, count=0, depth=0, fuel=FUEL, size=0;
_Noreturn void stop(const char *status, const char *reason) { printf("{\"status\":\"%s\",\"reason\":\"%s\"}\n",status,reason); exit(0); }
void tick(void) { if (!fuel) stop("RESOURCE_HELD","FUEL"); --fuel; }
void enter(void) { if (depth>=CALL_DEPTH) stop("RESOURCE_HELD","CALL_DEPTH"); ++depth; }
void leave(void) { --depth; }
void loop_check(uint64_t n) { if(n>LOOP_LIMIT) stop("RESOURCE_HELD","LOOP_LIMIT"); }
uint64_t allocate(uint64_t n) {
    if(n>HEAP_CELLS-used) stop("RESOURCE_HELD","HEAP_CELLS");
    if(count==ALLOCATIONS) stop("RESOURCE_HELD","ALLOCATIONS");
    ++count; offsets[count]=used; lengths[count]=n; used+=n; return count;
}
static void check_ref(uint64_t r) { if(!r || r>count || r>ALLOCATIONS) stop("ENVIRONMENT_FAILURE","INTERNAL_REF"); }
uint64_t length(uint64_t r) { check_ref(r); return lengths[r]; }
static uint64_t address(uint64_t r,uint64_t i) { if(i>=length(r)) stop("REFUSED","BOUNDS"); return offsets[r]+i; }
uint64_t load(uint64_t r,uint64_t i) { return memory[address(r,i)]; }
uint64_t store(uint64_t r,uint64_t i,uint64_t v) { memory[address(r,i)]=v; return v; }
uint64_t input_len(void) { return size; }
uint64_t input_byte(uint64_t i) { if(i>=size) stop("REFUSED","INPUT_BOUNDS"); return input[i]; }
uint64_t shift(uint64_t x,uint64_t y,int left) { if(y>=64) stop("REFUSED","SHIFT_RANGE"); return left ? x<<y : x>>y; }
int main(void) {
    size=fread(input,1,sizeof input,stdin);
    if(ferror(stdin)) stop("ENVIRONMENT_FAILURE","INPUT_IO");
    if(size>INPUT_MAX) stop("INPUT_REFUSED","INPUT_LIMIT");
    uint64_t value=ENTRY();
#if OUTPUT_ENTRY
    uint64_t r=load(value,0), n=load(value,1);
    if(n>length(r)) stop("REFUSED","OUTPUT_BOUNDS");
    for(uint64_t i=0;i<n;++i) if(load(r,i)>255) stop("REFUSED","OUTPUT_BYTE");
    printf("{\"status\":\"COMPUTED\",\"output_hex\":\"");
    for(uint64_t i=0;i<n;++i) printf("%02x",(unsigned)load(r,i));
    printf("\"}\n");
#else
    printf("{\"status\":\"COMPUTED\",\"value\":%" PRIu64 "}\n",value);
#endif
    return 0;
}
'''
class Emitter:
    def __init__(self,symbols):self.symbols=symbols;self.lines=[];self.depth=1;self.counter=0
    def line(self,s):self.lines.append('    '*self.depth+s)
    def fresh(self):self.counter+=1;return 't'+str(self.counter)
    def temp(self,value=None):
        n=self.fresh();self.line('uint64_t '+n+(' = '+value if value is not None else '')+';');return n
    def begin(self,s):self.line(s+' {');self.depth+=1
    def end(self):self.depth-=1;self.line('}')
    def expr(self,e,env):
        op=e['op'];self.line('tick();')
        def sub(k):return self.expr(e[k],env)
        if op=='const':return self.temp(f'UINT64_C({e["value"]})')
        if op=='var':return self.temp(env[e['name']])
        if op=='let':v=sub('value');self.line(f'(void){v};');return self.expr(e['body'],{**env,e['name']:v})
        if op=='if':
            c=sub('condition');r=self.temp();self.begin('if ('+c+')');v=sub('yes');self.line(f'{r} = {v};');self.end();self.begin('else');v=sub('no');self.line(f'{r} = {v};');self.end();return r
        if op=='require':
            c=sub('condition');self.line(f'if (!{c}) stop("REFUSED","REQUIRE");');return sub('body')
        if op=='fold':
            n=sub('count');self.line(f'loop_check({n});');a=sub('initial');i=self.fresh();self.begin(f'for (uint64_t {i}=0; {i}<{n}; ++{i})');v=self.expr(e['body'],{**env,e['index']:i,e['acc']:a});self.line(f'{a} = {v};');self.end();return a
        if op=='while':
            a=sub('initial');i=self.temp('0');self.begin('for (;;)');v=self.expr(e['condition'],{**env,e['name']:a});self.line(f'if (!{v}) break;');self.line(f'loop_check({i}+1);');b=self.expr(e['body'],{**env,e['name']:a});self.line(f'{a} = {b}; ++{i};');self.end();return a
        if op in ('and','or'):
            a=self.expr(e['args'][0],env);r=self.temp(a);self.begin('if ('+('' if op=='and' else '!')+r+')');b=self.expr(e['args'][1],env);self.line(f'{r} = {b};');self.end();return r
        a=[self.expr(x,env) for x in e['args']]
        if op=='record':
            r=self.temp(f'allocate({len(a)})');
            for i,v in enumerate(a):self.line(f'store({r},{i},{v});')
            return r
        if op=='field':return self.temp(f'load({a[0]},{e["index"]})')
        if op=='call':return self.temp(self.symbols[e['module'],e['function']]+'('+','.join(a)+')')
        if op in ('alloc','length','load','store','input_len','input_byte'):return self.temp(('allocate' if op=='alloc' else op)+'('+','.join(a)+')')
        if op in ('shl','lshr'):return self.temp(f'shift({a[0]},{a[1]},{int(op=="shl")})')
        if op=='not':return self.temp('!'+a[0])
        operators={'add':'+','sub':'-','mul':'*','band':'&','bor':'|','bxor':'^','lt':'<','eq':'=='}
        return self.temp(a[0]+operators[op]+a[1])

def emit(image):
    image=validate_image(image);mods=image['objects'];symbols={(o['module'],f):'mcct_fn_'+str(i) for i,(o,f) in enumerate((o,f) for o in mods for f in sorted(o['functions']))}
    prototypes=[];units={}
    for o in mods:
        for f,v in sorted(o['functions'].items()):
            symbol=symbols[o['module'],f];params=', '.join('uint64_t p'+str(i) for i in range(len(v['params']))) or 'void';prototypes.append(f'uint64_t {symbol}({params});')
    units['runtime.h']=HEADER+'\n'.join(prototypes)+'\n#endif\n'
    limits=image['config']['limits'];units['runtime.c']=''.join(f'#define {k.upper()} UINT64_C({v})\n' for k,v in sorted(limits.items()))+'#define ENTRY '+symbols[tuple(image['config']['entry'])]+'\n'+'#define OUTPUT_ENTRY '+str(int(next(o for o in mods if o['module']==image['config']['entry'][0])['functions'][image['config']['entry'][1]]['returns']=='rec_ru'))+'\n'+RUNTIME
    for idx,o in enumerate(mods):
        lines=['#include "runtime.h"']
        for f,v in sorted(o['functions'].items()):
            p=['p'+str(i) for i in range(len(v['params']))];s=symbols[o['module'],f];e=Emitter(symbols);e.line('enter();');r=e.expr(v['body'],dict(zip((n for n,t in v['params']),p)));e.line('leave();');e.line('return '+r+';');lines.append('uint64_t '+s+'('+(', '.join('uint64_t '+x for x in p) or 'void')+') {\n'+'\n'.join(e.lines)+'\n}')
        units[f'module_{idx}.c']='\n'.join(lines)+'\n'
    return units

def build(image,out,compiler):
    if compiler not in ('gcc','clang'):raise ValueError('COMPILER')
    path=shutil.which(compiler)
    if not path:raise FileNotFoundError(compiler)
    d=Path(out).resolve();d.mkdir(parents=True,exist_ok=False);units=emit(image)
    for n,s in units.items():(d/n).write_text(s,encoding='ascii',newline='\n')
    objects=[];commands=[];logs=[]
    def invoke(args):
        commands.append(args);p=subprocess.run([path,*args],cwd=d,capture_output=True,timeout=60,env={**os.environ,'LC_ALL':'C'});logs.append({'argv':args,'returncode':p.returncode,'stdout':p.stdout.decode('utf8','replace'),'stderr':p.stderr.decode('utf8','replace')})
        if p.returncode:
            (d/'build-log.json').write_text(json.dumps(logs,indent=2));raise RuntimeError('NATIVE_BUILD_FAILED')
    for n in sorted(units):
        if n.endswith('.c'):
            obj=n[:-2]+'.o';invoke(['-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-variable','-Wno-unused-parameter','-c',n,'-o',obj]);objects.append(obj)
    invoke([*objects,'-o','entry']);(d/'build-log.json').write_text(json.dumps(logs,sort_keys=True,indent=2)+'\n');return d/'entry'

def run(executable,raw):
    try:
        p=subprocess.run([str(Path(executable).resolve())],input=raw,capture_output=True,timeout=30)
        if p.returncode or p.stderr:return {'status':'ENVIRONMENT_FAILURE','reason':'NATIVE_PROCESS'}
        r=json.loads(p.stdout)
        if type(r) is not dict or r.get('status') not in ('COMPUTED','REFUSED','INPUT_REFUSED','RESOURCE_HELD','ENVIRONMENT_FAILURE'):raise ValueError('OUTCOME')
        if r['status']=='COMPUTED':
            if set(r)=={'status','value'}:
                if type(r['value']) is not int or not 0<=r['value']<1<<64:raise ValueError('OUTCOME')
            elif set(r)=={'status','output_hex'}:
                if type(r['output_hex']) is not str or bytes.fromhex(r['output_hex']).hex()!=r['output_hex']:raise ValueError('OUTCOME')
            else:raise ValueError('OUTCOME')
        elif set(r)!={'status','reason'} or type(r['reason']) is not str:raise ValueError('OUTCOME')
        return r
    except (OSError,subprocess.TimeoutExpired,ValueError):return {'status':'ENVIRONMENT_FAILURE','reason':'NATIVE_OBSERVATION'}
