"""Ordinary builder qualification of a scoped native compiler. No archived ELF execution."""
import json,platform,statistics,subprocess,sys,time,zipfile,shutil
from pathlib import Path
from mcct_common import ROOT,need,sha,digest,dump,read,env,file_identity
from mcct.model import root
from ..selfhost.native import build
from ..selfhost.model import parse,evaluate
from ..selfhost.campaign import native_run
from ..selfhost2.trace import reference_trace,decode_trace
from ..selfhost2.campaign import putexe,disassemble
from ..dependencies import bind
from .fixtures import BASELINE,CANDIDATE,sources,cases,invalid_sources
from .diverse import emit
from .proof import query,immediate_query
from mcct_e.proof import Z3
from .api import VARIANTS

def campaign(private,parent_history,work,out,z3):
    work=Path(work).resolve();out=Path(out).resolve();need(ROOT not in work.parents and ROOT not in out.parents and ROOT not in (work,out),'OUTSIDE_SOURCE');need(sys.platform=='linux' and platform.machine()=='x86_64','HOST');work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
    pins={x['file']:x['sha256'] for x in read(ROOT/'spec/history-lock.json')};need(sha(parent_history)==pins['MCCT-0.7.0a1-EVIDENCE-AND-HISTORY.zip'],'PARENT_HISTORY_PIN')
    oldprefix='MCCT-0.7.0a1-EVIDENCE-HISTORY/sh2/clean-out/'
    tools={n:shutil.which(n) for n in ('gcc','clang','objdump')};need(all(tools.values()),'WITNESS_TOOLS');sol=Z3(z3)
    dump(out/'tools.json',{**{n:file_identity(v) for n,v in tools.items()},'solver':sol.identity,'python':file_identity(sys.executable),'native_PATH':'/nonexistent'})
    calls=0
    def invoke(p,src):
        nonlocal calls
        calls+=1;return native_run(p,src)
    def compile_c(raw,d,name,tool):
        src=d/(name+'.c');src.write_bytes(emit(raw));exe=d/(name+'.elf');cmd=[tools[tool],'-std=c17','-O2','-fno-strict-aliasing','-Wl,--build-id=none',src.name,'-o',exe.name];p=subprocess.run(cmd,cwd=d,env=env(),capture_output=True,timeout=60);(d/(name+'.log')).write_bytes(p.stdout+p.stderr);need(p.returncode==0,'C_WITNESS_BUILD_'+tool);dump(d/(name+'.build.json'),{'argv':cmd,'source_sha256':sha(src),'elf_sha256':sha(exe),'tool':file_identity(tools[tool])});return exe
    # Distinct actual seed realizations, then native generations from actual source.
    boot=out/'bootstrap';boot.mkdir();fixed={};bootrows=[];external_decodes=0
    for n,src in VARIANTS.items():
        raw=src.read_bytes();d=boot/n;d.mkdir();(d/'compiler.hlir').write_bytes(raw);seed=build(raw);p=putexe(d/'python-seed.elf',seed['elf']);t=reference_trace(raw);(d/'reference.typed.bin').write_bytes(t)
        a=invoke(p,raw);need(a[0]==0,'SEED_COMPILE:'+n);g=putexe(d/'stage2.elf',a[1]);fixed[n]=g
        for i in (3,4):
            b=invoke(g,raw);need(b==a,'GEN_DRIFT:'+n);g=putexe(d/f'stage{i}.elf',b[1])
        need(invoke(g,b'(inspect '+raw+b')')==(0,t),'BOOT_TYPED:'+n)
        need(invoke(g,b'; format witness\n'+raw)==a,'BOOT_LAYOUT:'+n)
        seedrows=[]
        if n in ('baseline','compact'):
            for tool in ('gcc','clang'):
                c=compile_c(raw,d,tool+'-seed',tool);need(invoke(c,raw)==a,'DIVERSE_SEED:'+n+':'+tool);need(invoke(c,b'(inspect '+raw+b')')==(0,t),'DIVERSE_TRACE');seedrows.append({'tool':tool,'seed_sha256':sha(c),'output_sha256':sha(g),'typed_sha256':digest(t)})
        count=disassemble(tools['objdump'],g.read_bytes()[4096:],d);external_decodes+=count
        bootrows.append({'variant':n,'source_sha256':digest(raw),'source_bytes':len(raw),'typed_sha256':digest(t),'typed_nodes':len(decode_trace(t)),'python_seed_sha256':sha(p),'fixed_sha256':sha(g),'fixed_bytes':g.stat().st_size,'generations_equal':3,'diverse_seeds':seedrows,'decoded_instruction_records':count})
    # Reciprocal rebuilds: compilers need not generate equal bytes across lowering strategies;
    # each strategy's successor must regenerate its own fixed point.
    cross=[]
    for n in ('baseline','compact'):
        other='compact' if n=='baseline' else 'baseline';a=invoke(fixed[n],VARIANTS[other].read_bytes());need(a[0]==0,'CROSS_COMPILE');d=boot/n;v=putexe(d/('cross-'+other+'.elf'),a[1]);need(invoke(v,VARIANTS[other].read_bytes())==(0,fixed[other].read_bytes()),'CROSS_CONVERGE');cross.append({'producer':n,'subject':other,'intermediate_sha256':sha(v),'converged_sha256':sha(fixed[other])})
    with zipfile.ZipFile(parent_history) as h:need(h.read(oldprefix+'bootstrap/stage2.elf')==fixed['baseline'].read_bytes(),'PARENT_FIXED_POINT')
    dump(out/'bootstrap.json',bootrows);dump(out/'cross-bootstrap.json',cross)
    proofs=[];pd=out/'proofs';pd.mkdir()
    for name,q in [(f'prefix-{i}',query(i)) for i in range(1,49)]+[('immediate-u32',immediate_query())]:
        v=sol.run(q).strip();need(v=='unsat','PRIMITIVE_QUERY:'+name);(pd/(name+'.smt2')).write_text(q);proofs.append({'name':name,'query_sha256':digest(q.encode()),'status':v,'claim':'PRIMITIVE_ENCODED_RELATION_NOT_COMPILER_PROOF'})
    dump(out/'proofs.json',proofs)
    # Compile each app with all four variants, compare typed traces, and separately
    # compile an independently lowered C reference. Prefix variants must emit exact baseline bytes.
    modules=[];md=out/'modules';md.mkdir();paths={};parent_parity=0
    with zipfile.ZipFile(parent_history) as h:
        for name,raw,group in sources():
            d=md/name;d.mkdir();(d/'source.hlir').write_bytes(raw);t=reference_trace(raw);(d/'typed.bin').write_bytes(t);ps={};rr={}
            for n,p in fixed.items():
                a=invoke(p,raw);need(a[0]==0,'MODULE_COMPILE:'+name+':'+n);ps[n]=putexe(d/(n+'.elf'),a[1]);need(invoke(p,b'(inspect '+raw+b')')==(0,t),'MODULE_TRACE:'+name+':'+n);rr[n]={'elf_sha256':sha(ps[n]),'bytes':len(a[1])}
            need(ps['baseline'].read_bytes()==ps['prefix_eager'].read_bytes()==ps['prefix_scan'].read_bytes(),'PREFIX_ARTIFACT_DRIFT:'+name)
            need(rr['compact']['bytes']<=rr['baseline']['bytes'],'COMPACT_SIZE:'+name)
            if group!='sh3_fresh':need(h.read(oldprefix+'modules/'+name+'/native.elf')==ps['baseline'].read_bytes(),'PARENT_APPLICATION:'+name);parent_parity+=1
            c=compile_c(raw,d,'diverse-reference','gcc');paths[name]=[ps['baseline'],ps['compact'],c];rr['c_reference']={'elf_sha256':sha(c),'bytes':c.stat().st_size};cnt=disassemble(tools['objdump'],ps['compact'].read_bytes()[4096:],d);external_decodes+=cnt
            modules.append({'name':name,'group':group,'source_sha256':digest(raw),'typed_sha256':digest(t),'typed_nodes':len(decode_trace(t)),'artifacts':rr,'compact_decode_count':cnt})
    dump(out/'modules.json',modules)
    rows=[]
    for n,c,b,st,v in cases():
        obs=[]
        for p in paths[n]:
            r=invoke(p,b);need(r==(st,v),'CASE:'+n+':'+c+':'+p.name);obs.append({'status':r[0],'output_hex':r[1].hex(),'output_sha256':digest(r[1])})
        rows.append({'module':n,'case':c,'input_hex':b.hex(),'input_sha256':digest(b),'expected_status':st,'expected_hex':v.hex(),'observations':obs})
    dump(out/'observations.json',rows)
    controls=[]
    for n,b in invalid_sources():
        rr=[invoke(p,b) for p in fixed.values()];need(rr==[(10,b'')]*len(fixed),'REFUSAL:'+n);controls.append({'name':n,'source_hex':b.hex(),'status':[x[0] for x in rr],'output_bytes':[len(x[1]) for x in rr]})
    dump(out/'refusals.json',controls)
    # Compare same compiler inputs across versions; timing is observational and excluded from deterministic core.
    bench=[];common=[('baseline_source',BASELINE.read_bytes()),('compact_source',CANDIDATE.read_bytes())]
    for label,raw in common:
        expected={n:invoke(p,raw) for n,p in fixed.items()};need(all(s==0 for s,b in expected.values()),'TIMING_REFERENCE');samples={n:[] for n in fixed}
        for i in range(9):
            for n in (list(fixed) if i%2==0 else reversed(list(fixed))):
                t0=time.perf_counter_ns();a=invoke(fixed[n],raw);ns=time.perf_counter_ns()-t0;need(a==expected[n],'TIMING_ARTIFACT');samples[n].append(ns)
        bench.append({'subject':label,'source_sha256':digest(raw),'samples_ns':samples,'median_ns':{n:int(statistics.median(v)) for n,v in samples.items()},'metric':'PROCESS_WALL_TIME_INCLUDING_IO_AND_STARTUP','standing':'LOCAL_OBSERVATION_ONLY'})
    dump(out/'timing.json',bench)
    deps,dp=bind(private,work/'deps',('UCM','JNANA_STAGE_D'));dump(out/'dependencies.json',dp)
    from .governance import governance
    g=governance(bootrows,modules,proofs,bench);dump(out/'governance.json',g)
    from mcct_i.mcrm_bridge import actual_stdout,text
    cm=[]
    for m in modules:
        n=m['name'];rr=[r for r in rows if r['module']==n];expect=[{'case':r['case'],'status':r['expected_status'],'sha256':digest(bytes.fromhex(r['expected_hex']))} for r in rr];actual=[{'case':r['case'],'status':r['observations'][1]['status'],'sha256':r['observations'][1]['output_sha256']} for r in rr];x=actual_stdout(expect,text(actual),0,'NATIVE_SH3_SERIALIZED_OUTCOME_ADAPTER');need(x['verdict']['mcrm']=='behavior_match','MCRM');cm.append({'module':n,'comparison':x})
    dump(out/'mcrm.json',cm)
    upper=next(m for m in modules if m['name']=='ascii_upper_stream');migration={'schema':'mosaic.mcct.sh3.mosaiCOS.receiver.v1','historical_subject':'CAPABILITY.TEXT.ASCII_UPPERCASE_FILE_TRANSFORM.V1','historical_source_archive_sha256':'665f53321a2d6d4b90bf758f02d72fc1761dcfa62fd8f46cde0f093de9f0ac41','candidate_source_sha256':upper['source_sha256'],'candidate_artifact_sha256':upper['artifacts']['compact']['elf_sha256'],'candidate_semantics':'ASCII_CASE_CONVERSION_OF_BOUNDED_FD0_FD1_STREAM','input_ceiling':4096,'source_file_api_correspondence':'HELD','replacement_authority':'NONE','activation':'PROHIBITED_UNTIL_EXTERNAL_ADMISSION','rollback':'KEEP_EXISTING_GCC_REALIZATION_AND_ASSEMBLY_UNCHANGED','live_ugk':'HELD','claims':'BOUNDED_STREAM_POSTCONDITION_ONLY','observation_cases':sum(r['module']=='ascii_upper_stream' for r in rows),'authority_effect':'NONE'};dump(out/'migration.json',migration)
    summary={'schema':'mosaic.mcct.sh3.summary.v1','standing':'INFORMATION_ONLY','authority_effect':'NONE','fixed_points':[{k:v for k,v in r.items() if k!='diverse_seeds'} for r in bootrows],'diverse_seed_routes':sum(len(r['diverse_seeds']) for r in bootrows),'reciprocal_convergence':len(cross),'modules':len(modules),'parent_exact_applications':parent_parity,'fresh_modules':sum(m['group']=='sh3_fresh' for m in modules),'module_compile_lanes':len(modules)*len(fixed),'typed_projection_matches':len(modules)*len(fixed),'cases':len(rows),'success_cases':sum(r['expected_status']==0 for r in rows),'refusal_cases':sum(r['expected_status']!=0 for r in rows),'application_execution_observations':len(rows)*3,'invalid_source_controls':len(controls),'source_refusal_runs':len(controls)*len(fixed),'process_calls':calls,'proofs_unsat':len(proofs),'decoded_instruction_records':external_decodes,'baseline_aggregate_bytes':sum(m['artifacts']['baseline']['bytes'] for m in modules),'compact_aggregate_bytes':sum(m['artifacts']['compact']['bytes'] for m in modules),'compact_smaller_modules':sum(m['artifacts']['compact']['bytes']<m['artifacts']['baseline']['bytes'] for m in modules),'rsc_size_selection':g['size']['selected_configuration']['CHOICE'],'amcas_requirements':g['requirements'],'amcas_obligations':len(g['amcas_ir']['obligations']),'mcrm_matches':len(cm),'proof_inventory_root':root(proofs),'modules_root':root(modules),'observations_root':root(rows),'refusals_root':root(controls),'migration_root':root(migration),'nonclaims':['NO_UNIVERSAL_CORRECTNESS','NO_FULL_DDC_PROOF','NO_WHOLE_MCCT_SELFHOST','NO_CANONICAL_MCIR_CEIR','NO_LIVE_UGK','NO_INDEPENDENT_ADMISSION','NO_RELEASE_AUTHORITY']};dump(out/'summary.json',summary)
    from mcct_semantics.evidence import from_directory
    dump(out/'identity-v2.json',from_directory(out))
    return summary
