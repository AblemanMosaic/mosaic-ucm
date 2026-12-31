#!/usr/bin/env python3
"""Separate process for freshly generated compiler outputs; not a sandbox."""
import sys, subprocess, platform, shutil, json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_semantics.reference import parse, SCALAR, STRUCTURED
from mcct_semantics.service import normalize,input_value,load_json,write,filehash
from mcct_common import env
from mcct_semantics.evidence import BOUNDARY
from mcct.model import root
out=Path(sys.argv[1]);lane=sys.argv[2];d=out/lane;raw=(out/'source.hlir').read_bytes();cfg=load_json((out/'config.json').read_bytes());p=parse(raw,cfg['profile']);cases=load_json((out/'cases.json').read_bytes());data=[input_value(p,c) for c in cases];obs=[];art={};method={};state='OBSERVED';reason=None

def row(x):return {'state':'OBSERVED','outcome':x}
def artifact(f):art[str(f.relative_to(d))]=filehash(f)
def unavailable(s):
    global state,reason
    state='UNSUPPORTED';reason=s

def execution(exe,inp):
    r=subprocess.run([str(exe)],input=inp,capture_output=True,timeout=15,env={**env(),'PATH':'/nonexistent'},cwd=d)
    if r.returncode<0 or r.stderr or r.returncode==3:return {'state':'ENVIRONMENT_FAILURE','outcome':None,'exit':r.returncode,'stdout_hex':r.stdout.hex(),'stderr_sha256':__import__('hashlib').sha256(r.stderr).hexdigest()}
    return row({'status':r.returncode,'output_hex':r.stdout.hex()})

def host_ok():return sys.platform=='linux' and platform.machine()=='x86_64'
if lane=='inherited-reference':
    if p.profile==SCALAR:
        from mcct_d.hlir import parse as old_parse
        from mcct.model import evaluate
        old=old_parse(raw)['graph'];obs=[row(evaluate(old,v)) for v in data]
    elif p.profile==STRUCTURED:
        from mosaic_mcct.hlir2.model import evaluate
        obs=[row(evaluate(raw,v)) for v in data]
    else:
        from mosaic_mcct.selfhost.model import evaluate
        obs=[row(normalize(p,evaluate(raw,v))) for v in data]
    method={'reference':'INHERITED_NOT_NORMATIVE'}
elif lane in ('baseline-native','compact-native'):
    if not host_ok():unavailable('LINUX_X86_64_REQUIRED')
    else:
        k=lane.split('-')[0];compiler=Path(cfg['compilers'][k]['path'])
        if filehash(compiler)!=cfg['compilers'][k]['sha256']:raise ValueError('COMPILER_PIN')
        exe=d/'app.elf';r=subprocess.run([str(compiler)],input=raw,capture_output=True,timeout=30,env={**env(),'PATH':'/nonexistent'},cwd=d);(d/'compiler.stderr').write_bytes(r.stderr)
        if r.returncode or not r.stdout.startswith(b'\x7fELF'):raise ValueError('NATIVE_COMPILATION_REFUSED')
        exe.write_bytes(r.stdout);exe.chmod(0o700);artifact(exe);obs=[execution(exe,v) for v in data];method={'compiler_sha256':filehash(compiler),'compiler_source_sha256':cfg['compilers'][k]['source_sha256'],'actual_native':True}
elif lane in ('gcc-c-projection','clang-c-projection'):
    cc=shutil.which(lane.split('-')[0])
    if not cc or not host_ok():unavailable('HOST_OR_COMPILER_UNAVAILABLE')
    else:
        from mosaic_mcct.selfhost3.diverse import emit
        c=d/'app.c';c.write_bytes(emit(raw));exe=d/'app.elf';r=subprocess.run([cc,'-std=c17','-O2','-fno-strict-aliasing','-Wl,--build-id=none',str(c),'-o',str(exe)],capture_output=True,timeout=60,env=env(),cwd=d);(d/'compiler.stderr').write_bytes(r.stderr)
        if r.returncode:raise ValueError('C_WITNESS_BUILD')
        artifact(c);artifact(exe);obs=[execution(exe,v) for v in data];method={'compiler_sha256':filehash(cc),'actual_native':True,'shared_legacy_frontend':True}
elif lane in ('gcc-gimple','clang-llvm'):
    kind='gimple' if lane=='gcc-gimple' else 'llvm';cc=shutil.which('gcc' if kind=='gimple' else 'clang')
    if not cc or not host_ok():unavailable('HOST_OR_COMPILER_UNAVAILABLE')
    else:
        from mosaic_mcct.conventional import compile_module,functions
        from mosaic_mcct.api import emit
        from mcct_d.hlir import parse as old_parse
        from mcct_f.gimple import decode
        g=old_parse(raw)['graph'];symbol='mcct_'+p.name;w=d/'build';r=compile_module(emit(raw,kind),kind,w,symbols=[symbol]);lib,f=functions(w/'kernels.so',[(symbol,g)]);obs=[row(decode(f[symbol](*[v[x] for x in g['inputs']]))) for v in data]
        for f0 in sorted(w.iterdir()):
            if f0.is_file():artifact(f0)
        method={'compiler_sha256':filehash(cc),'actual_native':True,'shared_legacy_frontend':True}
elif lane=='riscv-model':
    from mosaic_mcct.api import compile_hlir
    from mcct_g.machine import execute
    t='rv32im_ilp32';q=compile_hlir(raw,t,'COMPACT');f=d/'entry.o';f.write_bytes(q['object']);artifact(f);f=d/'entry.text.bin';f.write_bytes(q['code']);artifact(f);obs=[row(execute(q['code'],32,True,[v[k] for k in p.syntax[1]])['outcome']) for v in data];method={'actual_native':False,'local_instruction_model':t}
elif lane in ('x86-64-native','aarch64-model'):
    from mosaic_mcct.hlir2.native.machine import flatten,outcome
    if lane=='x86-64-native' and not host_ok():unavailable('LINUX_X86_64_REQUIRED')
    else:
        if lane=='x86-64-native':
            from mosaic_mcct.hlir2.portable.host import Host
            m=Host(raw);q=m.artifact
        else:
            from mosaic_mcct.hlir2.portable.lower import compile_portable
            from mosaic_mcct.hlir2.portable.arm_machine import ArmMachine
            q=compile_portable(raw,'aarch64_aapcs64');m=ArmMachine(q['code'],q['receipt']['stack_bytes'])
        a=q['abi'];f=d/'entry.o';f.write_bytes(q['object']);artifact(f);f=d/'entry.text.bin';f.write_bytes(q['code']);artifact(f)
        for v in data:
            r=m.run(flatten(a,v),a['input_words'],a['output_words']);obs.append(row(outcome(a,r['status_code'],r['words'])))
        if lane=='x86-64-native':m.close()
        method={'actual_native':lane=='x86-64-native','local_instruction_model':lane=='aarch64-model'}
else:raise ValueError('LANE')
if state!='OBSERVED':obs=[{'state':state,'outcome':None} for _ in cases]
write(d/'lane.json',{'schema':'mcct.witness.lane.v1','method':lane,'method_details':method,'state':state,'reason':reason,'artifacts':art,'observations':obs,**BOUNDARY})
