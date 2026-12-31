"""Ordinary qualification and passive replay for the bounded whole journal."""
import hashlib,json,os,platform,shutil,statistics,subprocess,sys
from pathlib import Path
from . import journal as j,knowledge as k
from mcct_general2 import frontend as f,reference as ir,source_oracle as oracle,native as cn,campaign as r2
from mcct_general3 import direct
from mcct_general import campaign as v1
from mcct_semantics.evidence import compare
from mosaic_mcct.selfhost.campaign import native_run
from mosaic_mcct.selfhost2.campaign import putexe
ROOT=j.ROOT;PARENT='2939ee2bfa7e0b35eecb981dfd31513d23643665aab3124f98fcde1b7a90db5b';FIXED=v1.FIXED
BOUND={**direct.BOUND,'live_effect_grants':0};TOOLS=('gcc','clang')
RSC_SOURCE='fixtures/substrate2/rsc.hlir'
need=j.need;sha=k.sha;save=k.save;normalize=r2.normalize;obs=r2.obs

def inventory(d):
    return {p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file() and p.relative_to(d).as_posix() not in ('occurrence.json','summary.json')}

def descriptor(c):
    return {'id':c['id'],'private':c['private'],'input_bytes':len(c['raw']),'input_sha256':sha(c['raw']),'expected':normalize(c['expected']),'source_and_ir_required':c['semantic'],'split_required':c['split']}

def subject(im,split,supp,ultra):
    return {'schema':'mcct.t3r4.subject.v1','source_manifest_sha256':sha((ROOT/'SHA256SUMS').read_bytes()),'parent_archive_sha256':PARENT,'whole_image_root':im['image_root'],'split_image_root':split['image_root'],'supplementary_sha256':j.PIN if supp else None,'ultra_core_sha256':k.ULTRA_PIN if ultra else None,'r049_kit_sha256':k.KIT_PIN if supp else None,'rsc_source_sha256':sha((ROOT/RSC_SOURCE).read_bytes()),'historical_compiler_fixed_sha256':FIXED,**BOUND}

def semantics(c,im,o):
    return [('source_oracle',oracle.execute(o,c['raw'])),('checked_ir',ir.evaluate(im,c['raw']))] if c['semantic'] else []

def summary(s,rows):
    matches=sum(r['exact_bytes_and_outcomes_agree'] and r['comparison']['disposition']=='MATCH_BOUNDED' for r in rows);private=next((r for r in rows if r['private']),None)
    return {'schema':'mcct.t3r4.summary.v1','status':'PASS_BOUNDED' if matches==len(rows) else 'HELD_OR_DISAGREEMENT','cases':len(rows),'matching_cases':matches,'source_ir_cases':sum(r['source_and_ir_required'] for r in rows),'split_cases':sum(r['split_required'] for r in rows),'whole_native_observations':sum(w['state']=='OBSERVED' and w['id'] in ('direct','gcc','clang') for r in rows for w in r['witnesses']),'split_native_calls':sum(r['split_calls'] or 0 for r in rows),'recorded_journal':None if private is None else {'rows':138,'input_bytes':private['input_bytes'],'input_sha256':private['input_sha256'],'output':private['expected'],'whole_invocations':1,'split_invocations':private['split_calls'],'exact_match':private['exact_bytes_and_outcomes_agree']},'subject_root':f.root('MCCT.T3R4.SUBJECT.V1',s),'correspondence_root':f.root('MCCT.T3R4.CORRESPONDENCE.V1',rows),**BOUND}

def bench_sample(lane,path,raw):
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','LC_ALL':'C'}
    p=subprocess.run([sys.executable,'-B',str(ROOT/'tools/maturity3r4-bench-worker.py'),lane,str(path.resolve())],input=raw,capture_output=True,timeout=120,env=env)
    need(p.returncode==0 and not p.stderr,'BENCH_WORKER');return json.loads(p.stdout)

def build_info(d):
    b=f.read_json(d/'build.json');return {'elf_bytes':b['elf_bytes'],'elf_sha256':b['elf_sha256'],'reserved_mapping_bytes':b['layout']['stack_start']+b['stack_bytes'],'stack_bytes':b['stack_bytes'],'relocations':b['relocations']}

def metric_rows(samples,whole,split):
    return {lane:{'samples':sum(x['lane']==lane for x in samples),'median_elapsed_ns':int(statistics.median(x['elapsed_ns'] for x in samples if x['lane']==lane)),'native_calls':next(x['calls'] for x in samples if x['lane']==lane),'max_worker_rss_kib':max(x['worker_maxrss_kib'] for x in samples if x['lane']==lane),'max_child_rss_kib':max(x['child_maxrss_kib'] for x in samples if x['lane']==lane),**info} for lane,info in [('whole',whole),('split',split)]}

def benchmark(d,whole,split,raw,expected):
    samples=[]
    # Three alternating matched pairs; separate worker per measurement. Includes
    # subprocess setup and output normalization, excludes build and worker startup.
    for i in range(3):
        for lane,path in ([('split',split),('whole',whole)] if i%2==0 else [('whole',whole),('split',split)]):
            row=bench_sample(lane,path,raw);row['pair']=i+1;samples.append(row)
    ok=all(x['outcome']==expected and x['calls']==(1 if x['lane']=='whole' else 276) for x in samples)
    metrics=metric_rows(samples,build_info(d/'direct/whole'),build_info(d/'direct/split'))
    return {'schema':'mcct.t3r4.benchmark.v1','status':'MATCHED_MEASUREMENT' if ok else 'HELD_BENCHMARK_DISAGREEMENT','samples':samples,'metrics':metrics,'measurement_scope':'Linux scratch host; 3 alternating pairs; worker internal wall time, includes native process calls, hosted framing and normalization, excludes builds/worker startup; max RSS per worker and largest child separately, not aggregate or isolated memory attribution; mmap reservation is not RSS',**BOUND}

def rsc_request(su,bench):
    metrics=bench['metrics'];values=lambda name:[metrics[lane][name] for lane in ('split','whole')]
    return {'subject_root':su['subject_root'],'eligible':[su['status']=='PASS_BOUNDED' and bench['status']=='MATCHED_MEASUREMENT']*2,'objectives':{'INVOCATIONS':{'measurement':'Observed native process calls for same recorded journal','values':values('native_calls')},'ELAPSED_NS':{'measurement':'Three-pair median builder host elapsed nanoseconds, not universal speed','values':values('median_elapsed_ns')},'MAPPING_BYTES':{'measurement':'Largest direct native per-process reserved virtual mapping bytes, excluding host worker and OS','values':values('reserved_mapping_bytes')}}}

def selection(d,supp,su,bench):
    if not supp:return {'status':'HELD_NO_RECORDED_WORKLOAD',**BOUND}
    if su['status']!='PASS_BOUNDED' or bench['status']!='MATCHED_MEASUREMENT':return {'status':'HELD_COMPARABILITY',**BOUND}
    req=rsc_request(su,bench);pre=k.rsc_donor(supp,req);legacy=d/'legacy';v1.legacy_app(legacy);src=(ROOT/RSC_SOURCE).read_bytes();a,b=native_run(legacy/'stage2.elf',src);need(a==0 and (a,b)==native_run(legacy/'stage3.elf',src),'RSC_BUILD');p=putexe(legacy/'rsc.elf',b);outputs={}
    for name,r in pre.items():
        st,out=native_run(p,bytes.fromhex(r['wire_hex']));need(st==0,'RSC_EXECUTION');outputs[name]=out.hex()
    req={**req,'native_outputs':outputs};checked=k.rsc_donor(supp,req);ok=all(r['native_matches'] for r in checked.values());return {'status':'PASS_SCOPED_PREFERENCE' if ok else 'HELD_RSC_DISAGREEMENT','request':req,'results':checked,'native_sha256':sha(b),'native_bytes':len(b),'admission':'NOT_ESTABLISHED',**BOUND}

def feedback(su,bench,sel,ultra):
    return {'schema':'mcct.t3r4.atlas-feedback.v1','standing':'FEEDBACK_PROPOSAL_NOT_ADMITTED','authority_effect':'NONE','g0':'CLOSED','subject_root':su['subject_root'],'correspondence_root':su['correspondence_root'],'benchmark_root':f.root('MCCT.T3R4.BENCHMARK.V1',bench),'selection_root':f.root('MCCT.T3R4.SELECTION.V1',sel),'ultra_observation_root':f.root('MCCT.T3R4.ULTRA.V1',ultra),'legend_root':k.LEGEND if ultra['status']=='READ_ONLY_INVESTIGATION' else None,'motif':'O024','motif_root':ultra.get('motif_root'),'screen_truth':ultra.get('motif_screen',{}).get('truth'),'observation':su['recorded_journal'],'holds':['O024_OUTPUT_AND_MATERIAL_OBSERVATION_EFFECT_OBLIGATIONS_OPEN','FUSED_INTERNAL_BODY_PREIMAGES_NOT_SEPARATELY_EXPORTED','FULL_INDEPENDENT_SOURCE_EXECUTION_ON_RECORDED_WHOLE_JOURNAL_NOT_RUN','WHOLE_BUFFER_NOT_INCREMENTAL_STREAMING','GENERAL_UNICODE_AND_UCL_OP_SCHEMA_HELD','NO_INDEPENDENT_REPRODUCTION','NO_LIVE_UGK','R049_TRUST_AND_PERMIT_NAMESPACE_JOIN_HELD','NO_ATLAS_MUTATION_OR_ADMISSION'],'negative_findings':['larger reserved per-process memory envelope; elapsed measurements are local and cost objectives can select different candidates'] if bench.get('status')=='MATCHED_MEASUREMENT' else []}

def calculate(out,supp,ultra,authorized):
    need(authorized,'EXPLICIT_SCRATCH_EXECUTION_OPT_IN_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');need(all(shutil.which(t) for t in TOOLS),'TOOLCHAIN')
    d=Path(out);d.mkdir();(d/'direct').mkdir();(d/'conventional').mkdir();im,o=j.make();sp=j.split_image();save(d/'whole-image.json',im);save(d/'split-image.json',sp);whole=direct.write(im,d/'direct/whole');split=direct.write(sp,d/'direct/split');need(sha(split.read_bytes())==f.read_json(ROOT/'spec/maturity3r4-parent.json')['retained_split_elf_sha256'],'SPLIT_ELF_PIN');conv={t:cn.build(im,d/'conventional'/t,t) for t in TOOLS};cases=j.roster(supp);rows=[]
    for c in cases:
        raw=c['raw'];lanes=[('direct',direct.run(whole,raw,'rec_ru')),*((t,cn.run(conv[t],raw)) for t in TOOLS),*semantics(c,im,o)];calls=None
        if c['split']:
            x,calls=j.split_run(split,raw);lanes.append(('split',x))
        w=[obs(name,x) for name,x in lanes];r={**descriptor(c),'split_calls':calls,'witnesses':w,'exact_bytes_and_outcomes_agree':all(x==c['expected'] for _,x in lanes),'comparison':compare(normalize(c['expected']),w)};rows.append(r);print(c['id'],r['comparison']['disposition'],file=sys.stderr,flush=True)
    s=subject(im,sp,supp,ultra);su=summary(s,rows);save(d/'subject.json',s);save(d/'rows.json',rows)
    priv=next((c for c in cases if c['private']),None)
    if priv is not None and su['status']=='PASS_BOUNDED':bench=benchmark(d,whole,split,priv['raw'],normalize(priv['expected']))
    else:bench={'status':'HELD_NO_MATCHED_RECORDED_WORKLOAD',**BOUND}
    save(d/'benchmark.json',bench);sel=selection(d,supp,su,bench);save(d/'selection.json',sel);u=k.ultra_observation(ultra,su['subject_root'],su['correspondence_root']);save(d/'ultra.json',u);save(d/'atlas-feedback.json',feedback(su,bench,sel,u))
    occ={'schema':'mcct.t3r4.occurrence.v1','subject_root':su['subject_root'],'correspondence_root':su['correspondence_root'],'host':{'system':platform.system(),'machine':platform.machine(),'kernel':platform.release(),'python':sys.version.split()[0]},'tools':{t:{'version':subprocess.check_output([t,'--version']).decode().splitlines()[0],'sha256':sha(Path(shutil.which(t)).read_bytes())} for t in TOOLS},'artifacts':inventory(d),**BOUND};save(d/'occurrence.json',occ);result={**su,'benchmark_status':bench['status'],'rsc_status':sel['status'],'ultra_status':u['status'],'occurrence_root':f.root('MCCT.T3R4.OCCURRENCE.V1',occ)};save(d/'summary.json',result);return result

def verify_build(d,image):
    b,frags,receipt=direct.build(image);need((d/'entry.elf').read_bytes()==b and f.read_json(d/'build.json')==receipt,'DIRECT_REBUILD');need({p.name for p in d.iterdir()}=={'entry.elf','build.json',*(x['name']+'.fragment.json' for x in frags)},'DIRECT_INVENTORY')
    for x in frags:need(f.read_json(d/(x['name']+'.fragment.json'))==x,'FRAGMENT_REBUILD')

def verify(out,supp,ultra):
    d=Path(out);need(not any(p.is_symlink() for p in d.rglob('*')),'SYMLINK');read=lambda n:f.read_json(d/(n+'.json'));s,rows,bench,sel,u,fb,occ,result=map(read,('subject','rows','benchmark','selection','ultra','atlas-feedback','occurrence','summary'));im,o=j.make();sp=j.split_image();need(s==subject(im,sp,supp,ultra),'SUBJECT');need(occ['artifacts']==inventory(d) and all(occ[x]==v for x,v in BOUND.items()),'INVENTORY');need(read('whole-image')==im and read('split-image')==sp,'IMAGE');verify_build(d/'direct/whole',im);verify_build(d/'direct/split',sp);need(sha((d/'direct/split/entry.elf').read_bytes())==f.read_json(ROOT/'spec/maturity3r4-parent.json')['retained_split_elf_sha256'],'SPLIT_ELF_PIN')
    for t in TOOLS:
        for n,text in cn.emit(im).items():need((d/'conventional'/t/n).read_bytes()==text.encode('ascii'),'CONVENTIONAL_SOURCE')
    cases=j.roster(supp);need(len(rows)==len(cases),'ROSTER')
    for c,r in zip(cases,rows):
        need(all(r[x]==v for x,v in descriptor(c).items()),'INPUT_BINDING');ids=['direct','gcc','clang']+(['source_oracle','checked_ir'] if c['semantic'] else [])+(['split'] if c['split'] else []);need([w['id'] for w in r['witnesses']]==ids,'WITNESS_ROSTER');need(compare(r['expected'],r['witnesses'])==r['comparison'],'COMPARISON');need(r['exact_bytes_and_outcomes_agree']==all(w['state']=='OBSERVED' and w['outcome']==r['expected'] for w in r['witnesses']),'OUTCOME_DISPOSITION')
        if c['semantic']:need([obs(name,x) for name,x in semantics(c,im,o)]==r['witnesses'][3:5],'SEMANTIC_REPLAY')
        if not c['split']:need(r['split_calls'] is None,'UNDECLARED_SPLIT')
        elif r['exact_bytes_and_outcomes_agree']:need(r['split_calls']==2*c['raw'].count(b'\n'),'SPLIT_CALL_COUNT')
        else:need(type(r['split_calls']) is int and r['split_calls']>=0,'SPLIT_CALL_COUNT')
    su=summary(s,rows);priv=next((c for c in cases if c['private']),None)
    if priv is not None and su['status']=='PASS_BOUNDED':
        samples=bench['samples'];need(len(samples)==6 and [(x['pair'],x['lane']) for x in samples]==[(1,'split'),(1,'whole'),(2,'whole'),(2,'split'),(3,'split'),(3,'whole')],'BENCH_ROSTER');need(all(type(x[n]) is int and x[n]>0 for x in samples for n in ('elapsed_ns','worker_maxrss_kib','child_maxrss_kib')),'BENCH_NUMERIC');ok=all(x['outcome']==normalize(priv['expected']) and x['calls']==(1 if x['lane']=='whole' else 276) for x in samples);need(bench['status']==('MATCHED_MEASUREMENT' if ok else 'HELD_BENCHMARK_DISAGREEMENT') and bench['metrics']==metric_rows(samples,build_info(d/'direct/whole'),build_info(d/'direct/split')),'BENCH_REDUCTION')
    else:need(bench=={'status':'HELD_NO_MATCHED_RECORDED_WORKLOAD',**BOUND},'UNDECLARED_BENCH')
    if supp and su['status']=='PASS_BOUNDED' and bench['status']=='MATCHED_MEASUREMENT':
        req=sel['request'];need({x:v for x,v in req.items() if x!='native_outputs'}==rsc_request(su,bench),'RSC_REQUEST');need(all(sha((d/'legacy'/n).read_bytes())==FIXED for n in ('stage2.elf','stage3.elf')),'LEGACY_FIXED_POINT');need(sha((d/'legacy/rsc.elf').read_bytes())==sel['native_sha256'] and (d/'legacy/rsc.elf').stat().st_size==sel['native_bytes'],'RSC_ARTIFACT');v=k.rsc_donor(supp,req);need(v==sel['results'] and sel['status']==('PASS_SCOPED_PREFERENCE' if all(x['native_matches'] for x in v.values()) else 'HELD_RSC_DISAGREEMENT'),'RSC_REPLAY')
    else:need(sel=={'status':'HELD_NO_RECORDED_WORKLOAD' if not supp else 'HELD_COMPARABILITY',**BOUND},'UNDECLARED_SELECTION')
    need(u==k.ultra_observation(ultra,su['subject_root'],su['correspondence_root']),'ULTRA_REPLAY');need(fb==feedback(su,bench,sel,u),'FEEDBACK_REPLAY');need(occ['subject_root']==su['subject_root'] and occ['correspondence_root']==su['correspondence_root'],'ROOTS');need(result=={**su,'benchmark_status':bench['status'],'rsc_status':sel['status'],'ultra_status':u['status'],'occurrence_root':f.root('MCCT.T3R4.OCCURRENCE.V1',occ)},'SUMMARY');return {'status':'PASS_PASSIVE_RECORD_REPLAY','qualification_status':su['status'],'cases':len(rows),'source_ir_recomputed':su['source_ir_cases'],'direct_builds_regenerated':2,'archived_executables_run':False,**BOUND}
