"""Exact UCM binding, UCL-SH and actual LLVM/Wasm witnesses."""
import ctypes,json,subprocess,shutil,sys,collections
from pathlib import Path
from mcct_common import ROOT,read,dump,sha,env,file_identity,need
from mcct.model import root
from ..dependencies import bind
from .model import parse,execute
from .fixtures import cases,oracle
from .ucl import compile_bound,run_bound
from .governance import compile_obligations
from .llvm import emit,flatten,outcome,vector

def run(cmd,cwd):
    p=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env(),capture_output=True,timeout=90)
    if p.returncode:raise RuntimeError('command '+str(cmd)+'\n'+p.stderr.decode(errors='replace'))
    return p.stdout

def campaign(private,work,out,only=None):
    private=Path(private).resolve();out=Path(out).resolve();work=Path(work).resolve();need(not out.exists() and not work.exists(),'NEW_DIRS');out.mkdir(parents=True);work.mkdir(parents=True);deps,records=bind(private,work/'deps',('UCM',));u=deps['UCM'];dump(out/'dependency.json',records)
    from uclsh.vm import Machine
    from uclsh.canonical import canonical_bytes
    from llvmlite import binding
    import llvmlite
    clang=shutil.which('clang');node=shutil.which('node');need(clang and node,'CLANG_NODE_REQUIRED');dump(out/'tools.json',{'clang':file_identity(clang),'node':file_identity(node),'llvmlite':llvmlite.__version__,'python':sys.version.split()[0]})
    rows=[];counts=collections.Counter();results=collections.Counter()
    for p in sorted((ROOT/'fixtures/hlir2').glob('*.hlir')):
        name=p.stem
        if only and name not in only:continue
        raw=p.read_bytes();d=parse(raw);need(parse(d['normalized_hlir'].encode())['ir_root']==d['ir_root'],'ROUNDTRIP');dest=out/name;dest.mkdir();w=work/name;w.mkdir();dump(dest/'model.json',d);(dest/'normalized.hlir').write_text(d['normalized_hlir']);g=compile_obligations(raw);dump(dest/'governance.json',g);counts['cm1_requirements']+=g['requirement_count'];counts['amcas_obligations']+=len(g['amcas_ir']['obligations']);counts['rsc_configurations']+=len(g['configurations']);counts['rsc_refusals']+=1
        ub,artifact=compile_bound(raw,u);(dest/'ucl.json').write_bytes(ub);(dest/'ucl-compiled.json').write_bytes(canonical_bytes(artifact));machine=Machine(artifact);counts['ucl_compiler_agreements']+=1
        llvm,abi=emit(raw);binding.parse_assembly(llvm).verify();(dest/'entry.ll').write_text(llvm);dump(dest/'abi.json',abi);counts['llvm_modules']+=1
        vs=cases(name);exp=[oracle(name,v) for v in vs];ww=[flatten(abi,v) for v in vs];trans=[]
        for v,e in zip(vs,exp):
            a=execute(raw,v);need(a['outcome']==e,'LOCAL_DIVERGENCE_'+name);b=run_bound(raw,v,machine);need(b==e,'UCL_DIVERGENCE_'+name);counts['local_calls']+=1;counts['ucl_calls']+=1;results[e.get('reason','OK')]+=1;trans.append({'input':v,'expected':e,'local':a['outcome'],'local_steps':a['steps'],'ucl':b,'ucl_steps':machine.steps})
        dump(dest/'cases.json',trans);libs=[];lane_hashes={}
        for opt in ('O0','O2'):
            so=dest/(opt+'.so');o=dest/(opt+'.o');run([clang,'-'+opt,'-fPIC','-x','ir','-c',dest/'entry.ll','-o',o],w);run([clang,'-shared',o,'-o',so],w);lib=ctypes.CDLL(str(so));libs.append(lib);f=lib.mcct_entry;ptr=ctypes.POINTER(ctypes.c_uint32);f.argtypes=[ptr,ctypes.c_uint32,ptr,ctypes.c_uint32];f.restype=ctypes.c_uint32;observations=[];ni=abi['input_words'];no=abi['output_words']
            def buffers(v):return (ctypes.c_uint32*max(ni,1))(*v),(ctypes.c_uint32*no)(*[0xdeadbeef]*no)
            for v,e in zip(ww,exp):
                a,b=buffers(v);s=f(a,ni,b,no);val=list(b);need(outcome(abi,s,val)==e and (not s or val==[0xdeadbeef]*no) and list(a)[:ni]==v,'NATIVE_DIVERGENCE_'+name);counts['native_calls']+=1;observations.append([s,val])
            a,b=buffers(ww[0]);s=f(a,ni+1,b,no);need(s==abi['status_codes']['ABI_LENGTH'] and list(b)==[0xdeadbeef]*no,'ABI_LENGTH_GUARD');counts['native_length_checks']+=1
            offset=0
            for param in abi['params']:
                t=param['type'];v=vector(t);base=v[0] if v else t
                if base!='u32':
                    a,b=buffers(ww[0]);a[offset]=2 if base=='bool' else 1<<int(base[1:]);s=f(a,ni,b,no);need(s==abi['status_codes']['INPUT_TYPE_OR_RANGE'] and list(b)==[0xdeadbeef]*no,'ABI_RANGE_GUARD');counts['native_range_checks']+=1;break
                offset+=v[1] if v else 1
            dump(dest/(opt+'-runtime.json'),observations);lane_hashes[opt]={'object':sha(o),'shared':sha(so),'transcript':root(observations)}
        wasm=dest/'entry.wasm';run([clang,'--target=wasm32-unknown-unknown','-O2','-x','ir',dest/'entry.ll','-nostdlib','-Wl,--no-entry','-Wl,--export=mcct_entry','-Wl,--export=__heap_base','-Wl,--export-memory','-o',wasm],w);rq=dest/'wasm-input.json';dump(rq,{'input_words':abi['input_words'],'output_words':abi['output_words'],'rows':ww});obs=json.loads(run([node,ROOT/'tools/hlir2-wasm-worker.js',wasm,rq],w));need(len(obs)==len(exp),'WASM_COUNT')
        for (s,b),e in zip(obs,exp):need(outcome(abi,s,b)==e and (not s or b==[0xdeadbeef]*abi['output_words']),'WASM_DIVERGENCE_'+name);counts['wasm_calls']+=1
        dump(dest/'wasm-runtime.json',obs);lane_hashes['wasm']={'object':sha(wasm),'transcript':root(obs)}
        for target,flags in [('rv32i',['--target=riscv32-unknown-elf','-march=rv32i','-mabi=ilp32']),('rv64im',['--target=riscv64-unknown-elf','-march=rv64im','-mabi=lp64']),('aarch64',['--target=aarch64-unknown-elf'])]:
            obj=dest/(target+'.o');run([clang,*flags,'-O2','-x','ir','-c',dest/'entry.ll','-o',obj],w);counts['cross_target_objects']+=1;lane_hashes[target]={'object':sha(obj),'standing':'OBJECT_GENERATION_ONLY'}
            if shutil.which('readelf'):(dest/(target+'-symbols.txt')).write_bytes(run(['readelf','-sW',obj],w))
        rows.append({'module':name,'cases':len(vs),'ir_root':d['ir_root'],'composition_root':root(g['composition']),'ucl_artifact_sha256':sha(dest/'ucl-compiled.json'),'llvm_sha256':sha(dest/'entry.ll'),'amcas_ir_root':g['amcas_ir']['ir_root'],'lanes':lane_hashes,'expected_transcript':root(exp)});print(name,len(vs),'PASS',flush=True)
    result={'schema':'mosaic.mcct.maturity.t1.replay.v1','modules':rows,'counts':dict(counts),'outcomes':dict(results),'standing':'INFORMATION_ONLY','authority_effect':'NONE','obligations_discharged':0,'general_equivalence':'NOT_ESTABLISHED','native_direct_structured':'HELD'};dump(out/'summary.json',result);return result
