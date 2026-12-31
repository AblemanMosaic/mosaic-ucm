"""K: workload-level transfer, actual CGRE/RSC and bounded compiler-cache research."""
import argparse,collections,hashlib,io,json,os,shutil,statistics,subprocess,sys,time,tracemalloc
from pathlib import Path
from mcct_common import ROOT,read,dump,sha,digest,need
from mcct.model import evaluate,root,canonical
from mcct_d.hlir import parse,render,decode_outcome
from mcct_d.llvm import emit as llvm
from mcct_f.gimple import emit as gimple
from mcct_g.lower import PROFILES
from mcct_g.machine import execute,instructions
from mcct_g.elf import build
from mcct_g.check import identity,observe,make_operator_harness
from mcct_h.lower import VARIANTS,lower
from mcct_h.rsc import select,POLICIES
from mcct_e.proof import Z3
from .dependencies import bind
from .api import LoweringCache,BOUNDARY
from .workloads import rows,inputs,value,new_proposals
from .cgre import build_engine,investigate
from .conventional import compile_module,functions,run,tool
MASK=0xffffffff
CHAIN={'fnv1a','djb2','poly31','lcg32','xorshift32','crc32_bit','adler_sum'}

def u64(v):return v['value'] if v['status']=='DEFINED' else 2**64-(1 if v['reason']=='SHIFT_RANGE' else 2)

def stream(row,seed,n):
    g=row['declaration']['graph'];state=row['initial'];out=[]
    for i,y in enumerate(inputs(row,seed,n)):
        x=state if row['id'] in CHAIN else value(seed,i,'x:'+row['id']);v={'x':x};
        if len(g['inputs'])==2:v['y']=y
        e=evaluate(g,v);need(e['status']=='DEFINED','WORKLOAD_UNDEFINED');out.append({'inputs':v,'outcome':e});state=e['value']
    return out

def metrics(g,code,p,cases):
    x,m,_,_=PROFILES[p];steps=0;mx=0;h=hashlib.sha256()
    for i,c in enumerate(cases):
        rr=execute(code,x,m,[c['inputs'][k] for k in g['inputs']],seed=i+1);need(rr['outcome']==c['outcome'],'DIRECT_OUTCOME');steps+=rr['steps'];mx=max(mx,rr['steps']);h.update(canonical([c['inputs'],rr['outcome'],rr['steps']])+b'\n')
    return {'calls':len(cases),'steps':steps,'max_steps':mx,'transcript_sha256':h.hexdigest()}

def mcrm(exp,obs):
    from mcrm import compare
    e={'effect_class':'stdout','expected_exit':0,'expected_stdout':exp};o={'compile_ok':True,'execute_ok':True,'observed_exit':0,'observed_stdout':obs,'output_file_declared':False,'output_file_present':False};r=compare(e,o);need(r['mcrm']=='behavior_match' and exp==obs,'MCRM_DIVERGENCE');return r

def governance(u,out):
    from ucm.realization import project_to_ucl_tessera
    from uclsh.compiler import compile_module_text
    from uclsh.diverse_seed import compile_module_text_diverse
    from uclsh.canonical import canonical_bytes
    from uclsh.vm import Machine
    from mcct_d.ucl import lower as ucl
    from mcct_d.native import lower_specimen
    from ucm.native_core import execute_native_reference,lower_native_program
    g=out/'governance';g.mkdir();p=run([sys.executable,'-B',u/'tools/ucm.py','compile-amcas',ROOT/'contracts/amcas-contract.json'],u,g/'amcas');need(json.loads(p)==read(ROOT/'contracts/amcas-compiled-ir.json'),'AMCAS_PARENT_DRIFT');dump(g/'tessera.json',project_to_ucl_tessera(read(ROOT/'contracts/realization-space.json')))
    ds=[r['declaration'] for r in rows()];mod=ucl(ds,read(u/'fixtures/factorial.ucl.json'));raw=canonical_bytes(mod);a=compile_module_text(raw);b=compile_module_text_diverse(raw.decode());need(canonical_bytes(a)==canonical_bytes(b),'UCL_COMPILER_DIVERGENCE');(g/'ucl-module.json').write_bytes(raw);(g/'ucl-compiled.json').write_bytes(canonical_bytes(a));vm=Machine(a);w=[]
    for r in rows():
        for c in stream(r,'ucl',8):
            gg=r['declaration']['graph'];obs=vm.call('fn_'+r['id'],[c['inputs'][k] for k in gg['inputs']]);need(decode_outcome(obs)==c['outcome'],'UCL_WORKLOAD_DIVERGENCE');w.append({'id':r['id'],'inputs':c['inputs'],'value':obs})
    dump(g/'ucl-witness.json',w);return {'amcas_parent_exact':True,'ucl_compilers_equal':True,'ucl_calls':len(w),'tessera_projection_only':True,'pippi_binding':'HELD_CCP_CURRENT_USE_REQUIRED'}

def benchmark_cache(decls,out):
    # Entire compile+verify+ELF path from canonical input. Repeated graph build workload,
    # cache includes code and isolated copies of metadata, never semantic proof/admission.
    from .api import compile_hlir
    jobs=[(d['canonical_hlir'].encode(),p,'COMPACT') for d in decls for p in PROFILES];expected=None;timings={};counts={}
    samples={k:[] for k in ('uncached','cached')};last={}
    for rep in range(7):
        for kind in (('uncached','cached') if rep%2==0 else ('cached','uncached')):
            cache=LoweringCache(128) if kind=='cached' else None;hashes=[];start=time.perf_counter_ns()
            for _ in range(12):
                for raw,p,v in jobs:hashes.append(compile_hlir(raw,p,v,cache=cache)['receipt']['object_sha256'])
            samples[kind].append(time.perf_counter_ns()-start);need(expected is None or hashes==expected,'CACHE_ARTIFACT_DRIFT');expected=hashes;last[kind]=cache.stats() if cache else {'hits':0,'misses':len(hashes),'entries':0}
    for kind in ('uncached','cached'):
        cache=LoweringCache(128) if kind=='cached' else None;tracemalloc.start()
        for _ in range(3):
            for raw,p,v in jobs:compile_hlir(raw,p,v,cache=cache)
        _,peak=tracemalloc.get_traced_memory();tracemalloc.stop();timings[kind]={'wall_ns_samples':samples[kind],'median_ns':int(statistics.median(samples[kind])),'tracemalloc_peak_bytes':peak,'last_run_cache':last[kind],'calls_per_timed_run':len(jobs)*12}
    dump(out/'cache-timing.json',{'scope':'same-process repeated compilation; no persistent cache; timing host-specific; tracemalloc Python allocations only','artifact_transcript_root':root(expected),'results':timings});return {'jobs':len(jobs),'calls_per_run':len(expected),'artifact_transcript_root':root(expected),'cache_counts':{k:v['last_run_cache'] for k,v in timings.items()}}

def campaign(private,z3,work,out):
    work=Path(work).resolve();out=Path(out).resolve();need(not work.exists() and not out.exists(),'NEW_WORK_AND_OUT');work.mkdir(parents=True);out.mkdir(parents=True);deps,bindings=bind(private,work/'dependencies');dump(out/'dependencies.json',bindings);solver=Z3(z3);binary=build_engine(deps['CGRE_CORE'],work/'cgre-build',out/'cgre-build');dump(out/'solver.json',{k:v for k,v in solver.identity.items() if k!='path'});print('bound native CGRE',sha(binary),flush=True)
    cases={};specs=rows();all_decls=[];elig={};proofs=[];pd=out/'proposals';pd.mkdir()
    for r in specs:
        n=r['id'];d=r['declaration'];g=d['graph'];all_decls.append(d);train=stream(r,'training',48);held=stream(r,'heldout',192)
        # Single-argument deterministic PRNG streams would share prefix; use separate initial state.
        if len(g['inputs'])==1:
            alt=dict(r,initial=value('heldout',0,n));held=stream(alt,'heldout',192)
        # Exclude prior training inputs; do not use heldout for selection. For repeated byte inputs, retain only novel cases.
        seen={canonical(c['inputs']) for c in train};held=[c for c in held if canonical(c['inputs']) not in seen];need(held,'NO_HELDOUT');cases[n]={'training':train,'heldout':held};elig[n]=[('original',d)]
        for i,c in enumerate(new_proposals(g)):
            ident=n+'_sd'+str(i);result=investigate(ident,g,c,solver,binary,pd/ident);proofs.append({'id':ident,'workload':n,**result});cand=parse(render(ident,c['graph']).encode());all_decls.append(cand)
            if result['eligible']:elig[n].append((ident,cand))
        print('workload',n,'eligible',len(elig[n]),flush=True)
    dump(out/'workloads.json',specs);dump(out/'cases.json',cases);dump(out/'proofs.json',proofs)
    # Local direct variant generation; actual RSC over graph and backend variants.
    direct=out/'direct';direct.mkdir();witness_tools=identity(out/'direct');selections=[];metrics_rows=[];calls=0;cache=LoweringCache(128);total_bytes={};work_totals={};external=[];harness=[]
    for p in PROFILES:
        x,m,_,_=PROFILES[p];dd=direct/p;dd.mkdir();funcs=[];code_map={};selected_funcs={pol:[] for pol in POLICIES};drows=[]
        for r in specs:
            n=r['id'];source=r['declaration'];g=source['graph'];tr=cases[n]['training'];he=cases[n]['heldout'];records=[];local={}
            for gi,(alt,d) in enumerate(elig[n]):
                gg=d['graph'];
                for vi,v in enumerate(VARIANTS):
                    key=alt+'_'+v.lower();symbol='mcct_'+n+'_'+key;code,plan,alloc=cache.lower(gg,p,v);need(instructions(code,x,m)==plan,'DIRECT_DECODE');funcs.append((symbol,code,plan));local[key]=(symbol,code,gg);code_map[symbol]=code;mt=metrics(g,code,p,tr);calls+=mt['calls'];pr=next((q for q in proofs if q['id']==alt),None);records.append({'choice':key,'symbol':symbol,'variant':v,'graph_root':d['graph_root'],'semantic_gate':True,'query_sha256':pr['query_sha256'] if pr else None,'local_witness':True,'code_sha256':digest(code),'train':mt,'metrics':{'BYTES':len(code),'TRAIN_STEPS':mt['steps'],'MAX_TRAIN_STEPS':mt['max_steps'],'REVISION_PENALTY':gi*len(VARIANTS)+vi}})
            # Held-out results only measured after all three selections frozen.
            choices={}
            for pol in POLICIES:
                s=select(read(ROOT/'contracts/realization-space.json'),{'source_root':source['graph_root']},p,pol,records);choices[pol]=s['selected'];selections.append({'workload':n,'target':p,'policy':pol,'selection':s});sy,code,gg=local[s['selected']];selected_funcs[pol].append((f'mcct_{n}',code))
            for rec in records:
                sy,code,gg=local[rec['choice']];mh=metrics(g,code,p,he);calls+=mh['calls'];metrics_rows.append({'workload':n,'target':p,**rec,'heldout':mh,'selected_by':[k for k,v in choices.items() if v==rec['choice']]})
            # Original baseline and selected WORK harness, external simulation if present.
            sy,code,gg=local[choices['WORK']];drows.append({'declaration':source,'function':'mcct_'+n,'cases':[{'inputs':c['inputs'],'expected':c['outcome']} for c in he[:16]]})
        obj,_,_=build([(n,c) for n,c,pl in funcs],x,m);(dd/'kernels.o').write_bytes(obj);external.append({'target':p,**observe(dd,p,funcs,witness_tools)})
        for pol,f in selected_funcs.items():
            blob,_,_=build(f,x,m);(dd/('selected-'+pol+'.o')).write_bytes(blob)
        op=dd/'operator';op.mkdir();shutil.copyfile(dd/'selected-WORK.o',op/'kernels.o');h=make_operator_harness(op,p,drows,witness_tools);q=shutil.which('qemu-riscv'+str(x));
        if q:
            run([q,'operator-harness.elf'],op,op/'qemu',timeout=30);h.update(execution='QEMU_LINUX_USER_PASS',qemu_sha256=sha(q))
        harness.append({'target':p,**h});print('direct',p,flush=True)
    dump(out/'direct-metrics.json',metrics_rows);dump(out/'rsc-selections.json',selections);dump(out/'external-encoding.json',external);dump(out/'operator-harnesses.json',harness)
    # Conventional lanes: source and eligible variants compile using same signatures, plus held proof alternatives as explicitly unselected controls.
    sygraphs=[('mcct_'+d['computation'],d['graph']) for d in all_decls];symbols=[s for s,g in sygraphs];ll=llvm(all_decls);gi=gimple(sygraphs);con=out/'conventional';con.mkdir();jobs=[];expected=[]
    for d in all_decls:
        n=d['computation'];base=n.split('_sd')[0];g=d['graph'];sym='mcct_'+n
        for c in cases[base]['heldout']:
            # Candidates are independently checked against the original subject (even if rejected).
            jobs.append([sym,[c['inputs'][k] for k in g['inputs']]]);expected.append([sym,str(u64(c['outcome']))])
    dump(con/'requests.json',jobs);exp=''.join(json.dumps(e,separators=(',',':'))+'\n' for e in expected);(con/'expected.jsonl').write_text(exp);lanes=[]
    for kind,src in [('gimple',gi),('llvm',ll),('wasm',ll)]:
        d=con/kind;rec=compile_module(src,kind,d,symbols=symbols);actual=[];t=[]
        if kind=='wasm':
            o=run([tool('node'),ROOT/'tools/wasm-worker.js',d/'kernels.wasm',con/'requests.json'],d,d/'execute',timeout=60).decode()
        else:
            lib,funcs2=functions(d/'kernels.so',sygraphs)
            for sym,v in jobs:actual.append([sym,str(funcs2[sym](*v))])
            o=''.join(json.dumps(e,separators=(',',':'))+'\n' for e in actual)
            # Timed host Python/ctypes dispatch of exactly this fixture sequence (includes dispatch overhead).
            for rep in range(5):
                st=time.perf_counter_ns();checksum=0
                for _ in range(16):
                    for sym,v in jobs:checksum^=funcs2[sym](*v)
                t.append(time.perf_counter_ns()-st)
            dump(d/'host-timing.json',{'scope':'Python ctypes dispatch + native function execution; no hardware cycle or energy measurement','samples_ns':t,'calls_per_sample':len(jobs)*16})
        (d/'observed.jsonl').write_text(o);ver=mcrm(exp,o);lanes.append({'kind':kind,'calls':len(jobs),'artifact_sha256':rec['artifact_sha256'],'stdout_sha256':digest(o.encode()),'mcrm':ver});print('conventional',kind,len(jobs),flush=True)
    # UCL and native AMCAS through exact external sources.
    gov=governance(deps['UCM'],out);cache_summary=benchmark_cache([r['declaration'] for r in specs],out)
    size={};step={};changes=0
    for p in PROFILES:
        rs=[r for r in metrics_rows if r['target']==p];base=[r for r in rs if r['choice']=='original_baseline'];size[p]={'baseline':sum(r['metrics']['BYTES'] for r in base),'selected_size':sum(r['metrics']['BYTES'] for r in rs if 'SIZE' in r['selected_by'])};step[p]={'baseline':sum(r['heldout']['steps'] for r in base),'selected_work':sum(r['heldout']['steps'] for r in rs if 'WORK' in r['selected_by'])};changes+=sum(1 for r in rs if 'SIZE' in r['selected_by'] and 'WORK' not in r['selected_by'])
    summary={'schema':'mosaic.mcct.k.campaign.v1','status':'BOUNDED_BUILDER_EVIDENCE',**BOUNDARY,'workloads':len(specs),'graph_proposals':len(proofs),'eligible_proposals':sum(r['eligible'] for r in proofs),'direct_executions':calls,'direct_regions':len(metrics_rows),'direct_external_words':sum(r['decoded_words'] for r in external),'rsc_selections':len(selections),'objective_changes_size_vs_work':changes,'training_cases':sum(len(r['training']) for r in cases.values()),'heldout_cases':sum(len(r['heldout']) for r in cases.values()),'conventional_lanes':lanes,'conventional_calls':sum(l['calls'] for l in lanes),'size_bytes':size,'heldout_steps':step,'governance':gov,'cache':cache_summary,'qemu_executed':sum(h['execution']=='QEMU_LINUX_USER_PASS' for h in harness),'physical_execution':'HELD','energy':'NOT_MEASURED','upstream_source_rebuild':'HELD','nonclaims':['NOT_GENERAL_MEMORY_OR_EFFECTS','NOT_UNIVERSAL_EQUIVALENCE','NOT_PHYSICAL_PERFORMANCE','NO_RELEASE_AUTHORITY']};dump(out/'summary.json',summary);return summary
