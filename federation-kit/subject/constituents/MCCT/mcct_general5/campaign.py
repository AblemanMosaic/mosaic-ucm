"""R005 ordinary bounded qualification, direct rebuild and passive record replay."""
import json,os,platform,shutil,statistics,subprocess,sys
from pathlib import Path
from . import journal as j,knowledge as k
from mcct_general4 import journal as old,campaign as r4
from mcct_general2 import frontend as f,reference as ir,source_oracle as oracle,native as cn,campaign as r2
from mcct_general3 import direct
from mcct_general import campaign as v1
from mcct_semantics.evidence import compare
from mosaic_mcct.selfhost.campaign import native_run
from mosaic_mcct.selfhost2.campaign import putexe
ROOT=j.ROOT;BOUND={**direct.BOUND,'live_effect_grants':0};TOOLS=('gcc','clang');MODES=j.MODES
PARENT='1715917b4a6bfceeb2e80753231bde7d951486caa41b16bb07726da2a26a7b09';need=old.need;sha=k.sha;save=k.save;norm=r2.normalize;obs=r2.obs
LANES=('r004','plain','observe','split_observe')

def images():
    x={m:j.make(m) for m in MODES};im={m:v[0] for m,v in x.items()};o={m:v[1] for m,v in x.items()};im.update(r004=old.make()[0],split_observe=old.split_image());return im,o

def subject(im,supp,ultra):
    return {'schema':'mcct.t3r5.subject.v1','parent_archive_sha256':PARENT,'source_manifest_sha256':sha((ROOT/'SHA256SUMS').read_bytes()),'images':{m:v['image_root'] for m,v in im.items()},'supplementary_sha256':old.PIN if supp else None,'ultra_core_sha256':k.ULTRA_PIN if ultra else None,'r049_kit_sha256':k.KIT_PIN if supp else None,'historical_compiler_fixed_sha256':v1.FIXED,**BOUND}

def descriptor(c,m):
    return {'id':c['id'],'mode':m,'private':c['private'],'input_bytes':len(c['raw']),'input_sha256':sha(c['raw']),'expected':norm(j.expected(c['raw'],m)),'source_ir_required':c['semantic'],'retained_r004_required':m=='plain' and c['id']!='near_input_envelope','retained_split_required':m=='observe' and c['split'] and c['expected']['status']=='COMPUTED'}

def sem(c,m,im,o):return [('source_oracle',oracle.execute(o[m],c['raw'])),('checked_ir',ir.evaluate(im[m],c['raw']))] if c['semantic'] else []
def summary(s,rows):
    matched=sum(r['exact_match'] and r['comparison']['disposition']=='MATCH_BOUNDED' for r in rows);priv=[r for r in rows if r['private']];trace=next((r.get('trace') for r in priv if r['mode']=='observe'),None)
    return {'schema':'mcct.t3r5.summary.v1','status':'PASS_BOUNDED' if matched==len(rows) else 'HELD_OR_DISAGREEMENT','case_modes':len(rows),'matching_case_modes':matched,'source_ir_case_modes':sum(r['source_ir_required'] for r in rows),'native_candidate_observations':sum(w['state']=='OBSERVED' and w['id'] in ('direct','gcc','clang') for r in rows for w in r['witnesses']),'retained_r004_cases':sum(r['retained_r004_required'] for r in rows),'retained_split_cases':sum(r['retained_split_required'] for r in rows),'recorded_trace':None if trace is None else {'rows':len(trace['rows']),'trace_bytes':trace['trace_bytes'],'trace_sha256':trace['trace_sha256'],'all_exact':all(r['exact_match'] for r in priv),'trace_root':f.root('MCCT.T3R5.TRACE.V1',trace)},'subject_root':f.root('MCCT.T3R5.SUBJECT.V1',s),'correspondence_root':f.root('MCCT.T3R5.CORRESPONDENCE.V1',rows),**BOUND}

def bench_expected(raw,lane):return norm(j.expected(raw,'observe' if lane in ('observe','split_observe') else 'plain'))
def bench_metrics(d,samples):
    return {m:{**r4.build_info(d/'direct'/m),'median_elapsed_ns':int(statistics.median(x['elapsed_ns'] for x in samples if x['lane']==m)),'native_calls':next(x['calls'] for x in samples if x['lane']==m),'max_worker_rss_kib':max(x['worker_maxrss_kib'] for x in samples if x['lane']==m),'max_child_rss_kib':max(x['child_maxrss_kib'] for x in samples if x['lane']==m)} for m in LANES}
def bench_reduce(d,raw,samples):
    order=[(i+1,m) for i in range(3) for m in (LANES if i%2==0 else tuple(reversed(LANES)))];need([(x['round'],x['lane']) for x in samples]==order,'BENCH_ROSTER');need(all(type(x[k]) is int and x[k]>0 for x in samples for k in ('elapsed_ns','worker_maxrss_kib','child_maxrss_kib')),'BENCH_NUMERIC')
    ok=all(x['outcome']==bench_expected(raw,x['lane']) and x['calls']==(276 if x['lane']=='split_observe' else 1) for x in samples)
    return {'status':'MATCHED_MEASUREMENT' if ok else 'HELD_BENCHMARK_DISAGREEMENT','samples':samples,'metrics':bench_metrics(d,samples),'scope':'3 alternating four-lane rounds on builder Linux; wall time includes process and normalization, excludes worker startup/build; plain pair same output; observed pair same extended output; virtual mapping not RSS; max child and worker RSS are separate, not process tree total',**BOUND}
def benchmark(d,raw,paths):
    samples=[]
    for i in range(3):
        for m in (LANES if i%2==0 else tuple(reversed(LANES))):
            p=subprocess.run([sys.executable,'-B',str(ROOT/'tools/maturity3r5-bench-worker.py'),m,str(paths[m])],input=raw,capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','LC_ALL':'C'});need(p.returncode==0 and not p.stderr,'BENCH_WORKER');x=json.loads(p.stdout);x['round']=i+1;samples.append(x)
    return bench_reduce(d,raw,samples)
def rsc_request(su,bench):
    values=lambda key:[bench['metrics'][m][key] for m in ('r004','plain')]
    return {'subject_root':su['subject_root'],'eligible':[True,True],'objectives':{'INVOCATIONS':{'measurement':'Same plain ABI, observed native calls','values':values('native_calls')},'ELAPSED_NS':{'measurement':'Same plain ABI, local median elapsed ns','values':values('median_elapsed_ns')},'MAPPING_BYTES':{'measurement':'Same plain ABI, reserved native mapping bytes','values':values('reserved_mapping_bytes')}}}
def select(d,supp,su,bench):
    if not supp or su['status']!='PASS_BOUNDED' or bench['status']!='MATCHED_MEASUREMENT':return {'status':'HELD_COMPARABILITY_OR_INPUT','authority_effect':'NONE'}
    req=rsc_request(su,bench);pre=k.rsc_donor(supp,req);legacy=d/'legacy';v1.legacy_app(legacy);src=(ROOT/r4.RSC_SOURCE).read_bytes();st,b=native_run(legacy/'stage2.elf',src);need(st==0 and (st,b)==native_run(legacy/'stage3.elf',src),'RSC_BUILD');p=putexe(legacy/'rsc.elf',b);outputs={}
    for name,row in pre.items():
        st,out=native_run(p,bytes.fromhex(row['wire_hex']));need(st==0,'RSC_RUN');outputs[name]=out.hex()
    req={**req,'native_outputs':outputs};res=k.rsc_donor(supp,req);return {'status':'PASS_SCOPED_PREFERENCE' if all(x['native_matches'] for x in res.values()) else 'HELD_RSC_DISAGREEMENT','request':req,'results':res,'native_sha256':sha(b),'admission':'NOT_ESTABLISHED',**BOUND}
def trace_root(su):
    t=su['recorded_trace'];return t['trace_root'] if su['status']=='PASS_BOUNDED' and t and t['all_exact'] else None
def feedback(su,bench,sel,u):
    return {'schema':'mcct.t3r5.atlas-feedback.v1','standing':'FEEDBACK_PROPOSAL_NOT_ADMITTED','authority_effect':'NONE','g0':'CLOSED','subject_root':su['subject_root'],'correspondence_root':su['correspondence_root'],'benchmark_root':f.root('MCCT.T3R5.BENCHMARK.V1',bench),'selection_root':f.root('MCCT.T3R5.SELECTION.V1',sel),'ultra_root':f.root('MCCT.T3R5.ULTRA.V1',u),'motif':'O024','screen_truth':u.get('motif_screen',{}).get('truth'),'recorded_trace':su['recorded_trace'],'holds':['O024.P01_AND_P02_FORMAL_DISCHARGE_OPEN','STAGED_WHOLE_BUFFER_STDIN_STDOUT_NOT_STREAMING_IO','NO_GENERAL_FREE_OR_OWNERSHIP_SEMANTICS','FULL_PRIVATE_SOURCE_ORACLE_NOT_RUN','GENERAL_UNICODE_UCL_OP_SCHEMA_SIGNATURES_PERMIT_JOIN_HELD','NO_INDEPENDENT_REPRODUCTION_OR_LIVE_UGK','NO_ATLAS_MUTATION_OR_ADMISSION'],'note':'Separate observe and plain output contracts. Do not compare their costs as equivalent outputs; trace witnesses canonical body preimages only.'}
def calculate(out,supp,ultra,authorized):
    need(authorized,'EXPLICIT_SCRATCH_EXECUTION_OPT_IN_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');need(all(shutil.which(t) for t in TOOLS),'TOOLCHAIN');d=Path(out);d.mkdir();(d/'direct').mkdir();(d/'conventional').mkdir();im,o=images();paths={m:direct.write(im[m],d/'direct'/m) for m in LANES};save(d/'images.json',im);need(sha(paths['split_observe'].read_bytes())==f.read_json(ROOT/'spec/maturity3r4-parent.json')['retained_split_elf_sha256'],'SPLIT_ELF_PIN');need(sha(paths['r004'].read_bytes())==f.read_json(ROOT/'spec/maturity3r5-parent.json')['retained_r004_elf_sha256'],'R004_ELF_PIN')
    conv={(m,t):cn.build(im[m],d/'conventional'/(m+'-'+t),t) for m in MODES for t in TOOLS};cases=j.roster(supp);rows=[]
    for c in cases:
        for m in MODES:
            raw=c['raw'];des=descriptor(c,m);expected=j.expected(raw,m);a=direct.run(paths[m],raw,'rec_ru');lanes=[('direct',a),*((t,cn.run(conv[m,t],raw)) for t in TOOLS),*sem(c,m,im,o)];calls=None
            if des['retained_r004_required']:lanes.append(('retained_r004',direct.run(paths['r004'],raw,'rec_ru')))
            if des['retained_split_required']:
                x,calls=j.split_observe(paths['split_observe'],raw);lanes.append(('retained_split',x))
            matched=all(x==expected for _,x in lanes);trace=j.trace_info(raw,a) if m=='observe' and matched and a['status']=='COMPUTED' else None;w=[obs(n,x) for n,x in lanes];rows.append({**des,'witnesses':w,'exact_match':matched,'comparison':compare(norm(expected),w),'split_calls':calls,'trace':trace});print(c['id'],m,rows[-1]['comparison']['disposition'],file=sys.stderr,flush=True)
    s=subject(im,supp,ultra);su=summary(s,rows);save(d/'subject.json',s);save(d/'rows.json',rows);raw=next((c['raw'] for c in cases if c['private']),None);bench=benchmark(d,raw,paths) if raw is not None and su['status']=='PASS_BOUNDED' else {'status':'HELD_NO_MATCHED_RECORDED_WORKLOAD',**BOUND};save(d/'benchmark.json',bench);sel=select(d,supp,su,bench);save(d/'selection.json',sel);u=k.ultra_observation(ultra,su['subject_root'],su['correspondence_root'],trace_root(su));save(d/'ultra.json',u);save(d/'atlas-feedback.json',feedback(su,bench,sel,u));occ={'schema':'mcct.t3r5.occurrence.v1','subject_root':su['subject_root'],'correspondence_root':su['correspondence_root'],'host':{'system':platform.system(),'machine':platform.machine(),'kernel':platform.release(),'python':sys.version.split()[0]},'tools':{t:{'version':subprocess.check_output([t,'--version']).decode().splitlines()[0],'sha256':sha(Path(shutil.which(t)).read_bytes())} for t in TOOLS},'artifacts':r4.inventory(d),**BOUND};save(d/'occurrence.json',occ);result={**su,'benchmark_status':bench['status'],'rsc_status':sel['status'],'ultra_status':u['status'],'ultra_screen_truth':u.get('motif_screen',{}).get('truth'),'occurrence_root':f.root('MCCT.T3R5.OCCURRENCE.V1',occ)};save(d/'summary.json',result);return result

def verify(out,supp,ultra):
    d=Path(out);need(not any(p.is_symlink() for p in d.rglob('*')),'SYMLINK');read=lambda n:f.read_json(d/(n+'.json'));s,rows,bench,sel,u,fb,occ,result=map(read,('subject','rows','benchmark','selection','ultra','atlas-feedback','occurrence','summary'));im,o=images();need(s==subject(im,supp,ultra) and read('images')==im,'SUBJECT');need(occ['artifacts']==r4.inventory(d) and all(occ[x]==v for x,v in BOUND.items()),'INVENTORY')
    for m in LANES:r4.verify_build(d/'direct'/m,im[m])
    need(sha((d/'direct/r004/entry.elf').read_bytes())==f.read_json(ROOT/'spec/maturity3r5-parent.json')['retained_r004_elf_sha256'],'R004_ELF_PIN');need(sha((d/'direct/split_observe/entry.elf').read_bytes())==f.read_json(ROOT/'spec/maturity3r4-parent.json')['retained_split_elf_sha256'],'SPLIT_ELF_PIN')
    for m in MODES:
        for t in TOOLS:
            for n,text in cn.emit(im[m]).items():need((d/'conventional'/(m+'-'+t)/n).read_bytes()==text.encode('ascii'),'CONVENTIONAL_SOURCE')
    cases=j.roster(supp);roster=[(c,m) for c in cases for m in MODES];need(len(rows)==len(roster),'ROSTER')
    for (c,m),r in zip(roster,rows):
        des=descriptor(c,m);need(all(r[x]==v for x,v in des.items()),'CASE_BINDING');ids=['direct','gcc','clang']+(['source_oracle','checked_ir'] if c['semantic'] else [])+(['retained_r004'] if des['retained_r004_required'] else [])+(['retained_split'] if des['retained_split_required'] else []);w=r['witnesses'];need([x['id'] for x in w]==ids and compare(r['expected'],w)==r['comparison'],'WITNESS_ROSTER');need(r['exact_match']==all(x['state']=='OBSERVED' and x['outcome']==r['expected'] for x in w),'MATCH')
        if c['semantic']:need([obs(n,x) for n,x in sem(c,m,im,o)]==w[3:5],'SEMANTIC_REPLAY')
        if des['retained_split_required']:need(type(r['split_calls']) is int and (not r['exact_match'] or r['split_calls']==2*c['raw'].count(b'\n')),'SPLIT_CALLS')
        else:need(r['split_calls'] is None,'UNDECLARED_SPLIT')
        expected=j.expected(c['raw'],m);trace=j.trace_info(c['raw'],expected) if m=='observe' and r['exact_match'] and expected['status']=='COMPUTED' else None;need(r['trace']==trace,'TRACE_RECORD')
    su=summary(s,rows);raw=next((c['raw'] for c in cases if c['private']),None);need(bench==(bench_reduce(d,raw,bench['samples']) if raw is not None and su['status']=='PASS_BOUNDED' else {'status':'HELD_NO_MATCHED_RECORDED_WORKLOAD',**BOUND}),'BENCH_REPLAY')
    if supp and su['status']=='PASS_BOUNDED' and bench['status']=='MATCHED_MEASUREMENT':
        req=sel['request'];need({x:v for x,v in req.items() if x!='native_outputs'}==rsc_request(su,bench),'RSC_REQUEST');need(all(sha((d/'legacy'/n).read_bytes())==v1.FIXED for n in ('stage2.elf','stage3.elf')) and sha((d/'legacy/rsc.elf').read_bytes())==sel['native_sha256'],'LEGACY_IDENTITY');res=k.rsc_donor(supp,req);need(res==sel['results'] and sel['status']==('PASS_SCOPED_PREFERENCE' if all(x['native_matches'] for x in res.values()) else 'HELD_RSC_DISAGREEMENT'),'RSC_REPLAY')
    else:need(sel=={'status':'HELD_COMPARABILITY_OR_INPUT','authority_effect':'NONE'},'RSC_HELD')
    need(u==k.ultra_observation(ultra,su['subject_root'],su['correspondence_root'],trace_root(su)),'ULTRA_REPLAY');need(fb==feedback(su,bench,sel,u),'FEEDBACK_REPLAY');need(occ['subject_root']==su['subject_root'] and occ['correspondence_root']==su['correspondence_root'],'ROOTS');need(result=={**su,'benchmark_status':bench['status'],'rsc_status':sel['status'],'ultra_status':u['status'],'ultra_screen_truth':u.get('motif_screen',{}).get('truth'),'occurrence_root':f.root('MCCT.T3R5.OCCURRENCE.V1',occ)},'SUMMARY');return {'status':'PASS_PASSIVE_RECORD_REPLAY','qualification_status':su['status'],'case_modes':len(rows),'source_ir_recomputed':su['source_ir_case_modes'],'direct_builds_regenerated':len(LANES),'archived_executables_run':False,**BOUND}
