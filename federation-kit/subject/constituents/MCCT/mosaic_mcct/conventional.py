"""Installed-tool realization adapters; source rebuild not established."""
import ctypes,subprocess,shutil,os
from pathlib import Path
from mcct_common import sha,need,dump
from mcct_d.hlir import parse,decode_outcome
from mcct.model import evaluate,check_inputs
from .api import emit,BOUNDARY

def run(argv,cwd,log,timeout=90):
    cmd=list(map(str,argv));r=subprocess.run(cmd,cwd=cwd,capture_output=True,timeout=timeout,env={**os.environ,'LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1'});p=Path(log);p.with_suffix('.stdout').write_bytes(r.stdout);p.with_suffix('.stderr').write_bytes(r.stderr);dump(p.with_suffix('.json'),{'argv':cmd,'exit':r.returncode,'stdout_sha256':sha(p.with_suffix('.stdout')),'stderr_sha256':sha(p.with_suffix('.stderr'))});r.check_returncode();return r.stdout

def tool(name):
    p=shutil.which(name);need(p,'TOOL_UNAVAILABLE_'+name);return p

def compile_module(text,kind,work,*,symbols,profile='O2'):
    work=Path(work);work.mkdir(parents=True,exist_ok=False);need(profile in ('O0','O2','O3','Os'),'OPT_PROFILE');name='gcc' if kind=='gimple' else 'clang';compiler=tool(name);ext='input.gimple.c' if kind=='gimple' else 'input.ll';(work/ext).write_text(text)
    args=[compiler,'-'+profile,'-fPIC','-c',ext,'-o','kernels.o']
    if kind=='gimple':args.insert(1,'-fgimple')
    if kind=='wasm':args=[compiler,'--target=wasm32-unknown-unknown','-'+profile,'-nostdlib','-Wl,--no-entry','-Wl,--strip-all',*['-Wl,--export='+s for s in symbols],ext,'-o','kernels.wasm']
    need(kind in ('gimple','llvm','wasm'),'CONVENTIONAL_KIND');run(args,work,work/'compile');artifact=work/('kernels.wasm' if kind=='wasm' else 'kernels.o');receipt={'kind':kind,'profile':profile,'compiler':{'name':name,'sha256':sha(compiler),'version':run([compiler,'--version'],work,work/'version').decode().splitlines()[0]},'input_sha256':sha(work/ext),'artifact_sha256':sha(artifact),**BOUNDARY}
    if kind=='wasm':
        from mcct_j.wasm import regions
        receipt['regions']=regions(artifact.read_bytes(),symbols)
    else:
        from mcct_i.lineage import region_rows
        obs,codes,und=region_rows(artifact);need(set(codes)==set(symbols) and not und,'NATIVE_SYMBOLS');receipt['regions']=obs['regions'];run([compiler,'-shared','-Wl,--no-undefined','kernels.o','-o','kernels.so'],work,work/'link');receipt['linked_sha256']=sha(work/'kernels.so')
    dump(work/'compilation.json',receipt);return receipt

def functions(path,rows):
    lib=ctypes.CDLL(str(Path(path).resolve()));funcs={}
    for sym,g in rows:
        f=getattr(lib,sym);f.argtypes=[ctypes.c_uint32]*len(g['inputs']);f.restype=ctypes.c_uint64;funcs[sym]=f
    return lib,funcs
