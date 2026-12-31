"""Source-bound R008 reconstruction; only fixed fixtures under explicit authorization."""
import platform, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from mcct_boot4 import campaign as base
from mcct_boot4r3 import model as objects
from mcct_boot4r4 import model as boot
from mcct_general2 import frontend as frontend, reference as ir, source_oracle as oracle
from mcct_general3 import direct
from mcct_portable5 import campaign as prior, emit, model
from mcct_portable6 import plan
from mcct_portable7 import actions, campaign as p7
from mcct_portable8 import lower, campaign as p8
from mcct_risc5.target import execution_route
from . import fast_model
ROOT=lower.ROOT
STAGES=('object','link','portable_lowerer','encoder','finalizer')
TARGETS=lower.TARGETS
LIMIT=1_000_000_000
SHORT_LIMIT=3_000_000
BOUND={**prior.BOUND,'turn4_external_disposition':'HELD','adversarial_campaign':False}
need=base.need;save=base.save;load=base.load;blob=p8.blob
def desc(v):return {"status":"COMPUTED",**blob(objects.raw(v))} if v.get("status")=="COMPUTED" and "output_hex" in v else v.copy()

def catalog():
    rows=[];programs=lower.programs()
    for line in (ROOT/'spec/maturity5r8-stages.tsv').read_text().splitlines():
        n,entry,*fields=line.split();ss,cfg=programs[n];paths=fields[6:];src=[(ROOT/p).read_bytes() for p in paths]
        need(sorted(src)==sorted(ss) and cfg['entry']==[entry,'main'] and [cfg['limits'][k] for k in boot.LIMIT_KEYS]==list(map(int,fields[:6])),'STAGE_CATALOG')
        rows.append((n,src,cfg))
    need(tuple(n for n,_,_ in rows)==STAGES,'STAGE_ORDER');return rows

def write(p,b,executable=False):
    p.write_bytes(b)
    if executable:p.chmod(0o755)
    return p

def fresh_host(d):
    d.mkdir(parents=True,exist_ok=False)
    ps=p7.compile_native(d/'bootstrap');g=d/'bootstrap/generation';p=p8.build_lowerer(d,g);seed=d/'seed';seed.mkdir()
    for n,path in {'object':g/'object.elf','link':g/'link.elf','portable_lowerer':p,**ps}.items():
        if n in STAGES:write(seed/(n+'.elf'),path.read_bytes(),True)
    need(all((seed/(n+'.elf')).is_file() for n in STAGES),'SEED_ROSTER');return seed

def shell_rebuild(seed,out,host,target,runner):
    cmd=['sh',str(ROOT/'tools/hlir-portable-rebuild.sh'),'--authorize-fixture-execution',host,target,runner,str(seed),str(out)]
    try:p=subprocess.run(cmd,capture_output=True,timeout=600)
    except (OSError,subprocess.TimeoutExpired) as e:raise ValueError('REBUILD_ENVIRONMENT:'+type(e).__name__) from e
    rec={'returncode':p.returncode,'stdout':p.stdout.decode(errors='replace'),'stderr':p.stderr.decode(errors='replace')}
    save(out.parent/(out.name+'-shell.json'),rec)
    need(p.returncode==0,'SHELL_REBUILD:'+str(p.returncode)+':'+rec['stderr']);return rec

def image_records(gen,target):
    return {n:{'artifact':blob((gen/(n+'.elf')).read_bytes()),'structure':model.inspect((gen/(n+'.elf')).read_bytes(),target)[1]} for n in STAGES}

def check_shell(gen,target):
    # Independently reconstruct source object and link identities; verify action -> plan -> ELF.
    rec={}
    for n,ss,cfg in catalog():
        w=gen/('work-'+n);oo=[(w/(str(i+1)+'.obj')).read_bytes() for i in range(len(ss))]
        need(all(objects.computed(o)==objects.object_reference(s) for o,s in zip(oo,ss)),'SHELL_OBJECT:'+n)
        fr=objects.frame(oo,cfg['entry']);ln=(w/'linked.bin').read_bytes();req=lower.request(ln,cfg,target);act=(w/'actions.bin').read_bytes();pl=(w/'plan.bin').read_bytes();elf=(gen/(n+'.elf')).read_bytes()
        need((w/'link.req').read_bytes()==fr and objects.link_reference(fr)==objects.computed(ln) and (w/'lower.req').read_bytes()==req,'SHELL_LINK:'+n)
        need(actions.reference(act)==objects.computed(pl) and plan.reference(pl)==objects.computed(elf),'SHELL_ENCODE:'+n)
        rec[n]={'sources':[blob(s) for s in ss],'objects':[blob(x) for x in oo],'frame':blob(fr),'linked':blob(ln),'request':blob(req),'actions':blob(act),'plan':blob(pl),'elf':blob(elf)}
    return rec

def compile_chain(run,ss,cfg,target,expected):
    # The expectations never enter the actual compilation chain; they only compare.
    records=[]
    def stage(n,raw,exp):
        r=run(n,raw);v=r['outcome'];records.append({'stage':n,'input':blob(raw),'observation':{**r,'outcome':desc(v)},'expected':desc(exp)})
        if v['status']=='MODEL_HELD':return None
        need(v==exp,'MODEL_DISAGREEMENT:'+n);return objects.raw(v)
    oo=[]
    for s in ss:
        b=stage('object',s,objects.object_reference(s))
        if b is None:return None,records
        oo.append(b)
    frame=objects.frame(oo,cfg['entry']);ln=stage('link',frame,objects.link_reference(frame))
    if ln is None:return None,records
    req=lower.request(ln,cfg,target);act=stage('portable_lowerer',req,objects.computed(expected['actions']))
    if act is None:return None,records
    pl=stage('encoder',act,actions.reference(act))
    if pl is None:return None,records
    elf=stage('finalizer',pl,plan.reference(pl))
    if elf is None:return None,records
    need(elf==expected['elf'],'GENERATION_ELF_MISMATCH');return elf,records

def model_generation(engine,seed,baseline,target,out=None,limit=LIMIT):
    engines={n:engine.process(target,(seed/(n+'.elf')).read_bytes()) for n in STAGES};rows=[]
    if out is not None:out.mkdir(parents=True,exist_ok=False)
    for n,ss,cfg in catalog():
        exp={'actions':(baseline/('work-'+n)/'actions.bin').read_bytes(),'elf':(baseline/(n+'.elf')).read_bytes()}
        b,records=compile_chain(lambda stage,raw:engines[stage].run(raw,'rec_ru',max_steps=limit,chunk=4096),ss,cfg,target,exp)
        row={'program':n,'status':'MODEL_RESOURCE_HELD' if b is None else 'MATCH_EXACT','observations':records,'elf':None if b is None else blob(b)};rows.append(row)
        if out is not None:
            if b is not None:write(out/(n+'.elf'),b,True)
            save(out/'records.json',rows)
        print(target, 'rebuild', n,row['status'],sum(x['observation']['steps'] for x in records),flush=True)
    return rows

def build_roster(seed,d):
    """Fresh host compilation of the ordinary R004/R007 application roster."""
    d.mkdir(parents=True,exist_ok=False);programs=lower.programs();cache={};result={}
    for name in sorted({c['program'] for c in prior.roster()}):
        ss,cfg=programs[name];ln,_=p8.frame_native(seed,ss,cfg,cache);ret=direct.returns(frontend.link([frontend.compile_module(s) for s in ss],cfg));result[name]={}
        for t in TARGETS:
            raw=lower.request(ln,cfg,t);v=direct.run(seed/'portable_lowerer.elf',raw,'rec_ru');need(v['status']=='COMPUTED','ROSTER_LOWER');act=objects.raw(v);v=direct.run(seed/'encoder.elf',act,'rec_ru');need(v==actions.reference(act),'ROSTER_ENCODE');pl=objects.raw(v);v=direct.run(seed/'finalizer.elf',pl,'rec_ru');need(v==plan.reference(pl),'ROSTER_ELF');b=objects.raw(v)
            path=d/(name+'-'+t+'.elf');write(path,b,True);result[name][t]={'artifact':blob(b),'returns':ret}
    return result

def compare_models(d,engines,roster):
    rows=[];programs=lower.programs();cache={}
    for c in prior.roster():
        n=c['program'];ss,cfg=programs[n];exp=c['expected'];im=frontend.link([frontend.compile_module(s) for s in ss],cfg)
        need(ir.evaluate(im,c['raw'])==oracle.execute(oracle.check_sources(ss,cfg),c['raw'])==exp,'CASE_REFERENCE')
        for t in TARGETS:
            if (n,t) not in cache:
                elf=(d/(n+'-'+t+'.elf')).read_bytes();need(blob(elf)==roster[n][t]['artifact'],'CASE_IMAGE');cache[n,t]=[model.ProcessModel(t,elf),*(e.process(t,elf) for e in engines)]
            v=[p.run(c['raw'],roster[n][t]['returns'],max_steps=SHORT_LIMIT,chunk=17) for p in cache[n,t]]
            need(v[0]==v[1]==v[2] and v[0]['outcome']==exp,'MODEL_CORRESPONDENCE:'+c['id']+':'+t)
            rows.append({'id':c['id'],'program':n,'target':t,'input':blob(c['raw']),'expected':desc(exp),'observation':{**v[0],'outcome':desc(v[0]['outcome'])},'lanes':['python','gcc','clang']})
    return rows

def qualification_summary(rows,gens):
    complete=sum(all(r['status']=='MATCH_EXACT' for r in g) for v in gens.values() for g in v.values())
    holds=sum(r['status']=='MODEL_RESOURCE_HELD' for v in gens.values() for g in v.values() for r in g)
    return {'schema':'mcct.maturity5r8.reconstruction.v1','status':'PASS_BOUNDED_MODELED' if complete==4 else 'HELD_MODEL_RESOURCE','model_correspondence_cases':len(rows),'model_correspondence_observations':len(rows)*3,'shell_cross_generations':2,'shell_cross_images':10,'modeled_complete_generations':complete,'modeled_image_matches':sum(r['status']=='MATCH_EXACT' for v in gens.values() for g in v.values() for r in g),'modeled_stage_observations':sum(len(r['observations']) for v in gens.values() for g in v.values() for r in g),'modeled_instructions':sum(x['observation']['steps'] for v in gens.values() for g in v.values() for r in g for x in r['observations']),'model_resource_holds':holds,'native_target_executions':0,'qemu_executions':0,'target_selfhosting':'MODELED_ONLY' if complete==4 else 'NOT_ESTABLISHED',**BOUND}

def require_external(d):
    d=d.resolve();need(d!=ROOT and ROOT not in d.parents,"OUTPUT_INSIDE_SOURCE");return d

def qualify(d,authorized):
    d=require_external(d);need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','BUILDER_HOST');sys.setrecursionlimit(10000);d.mkdir(parents=True,exist_ok=False)
    save(d/'environment.json',{**base.metadata(),'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'model_limit':LIMIT,'short_model_limit':SHORT_LIMIT,'model_chunk':4096,'trace_format':'sha256 little-endian u32 byte PC',**BOUND})
    engines=[];builds={}
    for c in ('gcc','clang'):
        lib=d/(c+'-model.so');builds[c]=fast_model.build(lib,c);engines.append(fast_model.Engine(lib))
    save(d/'model-builds.json',builds);seed=fresh_host(d/'host');gen1={};first={}
    for t in TARGETS:
        td=d/t;td.mkdir();g=td/'g1';shell_rebuild(seed,g,'x86_64',t,'native');first[t]=check_shell(g,t);gen1[t]=g;save(td/'g1-records.json',first[t]);print(t,'shell cross-generation PASS',flush=True)
    # Cross-check the model before using its larger resource envelope.
    roster=build_roster(seed,d/'applications');save(d/'application-images.json',roster);rows=compare_models(d/'applications',engines,roster);save(d/'model-cases.json',rows);print("model overlap",len(rows),"PASS",flush=True)
    # Execute a fixed full generation on each target using GCC-built model; repeat with Clang-built model.
    def target_generations(t):
        g=gen1[t];records={}
        for i,e in ((2,engines[0]),(3,engines[1])):
            dest=d/t/('g'+str(i));rr=model_generation(e,g,gen1[t],t,dest);records['g'+str(i)]=rr
            if not all(r['status']=='MATCH_EXACT' for r in rr):break
            g=dest
        return records
    with ThreadPoolExecutor(max_workers=2) as pool:
        gens=dict(zip(TARGETS,pool.map(target_generations,TARGETS)))
    save(d/'generations.json',gens)
    s=qualification_summary(rows,gens);save(d/'summary.json',s);base.seal(d);return s

def verify_host_seed(seed):
    from mcct_boot4r4 import reference
    for n,ss,cfg in catalog():
        im=frontend.link([frontend.compile_module(s) for s in ss],cfg)
        need((seed/(n+'.elf')).read_bytes()==reference.build(im)[0],'HOST_SEED_REGEN:'+n)

def verify(d):
    """Archived ELF bytes are interpreted as data only. Fresh C model builds run on host."""
    count=base.check_manifest(d);sys.setrecursionlimit(10000)
    need(load(d/'environment.json')['source_manifest']==blob((ROOT/'SHA256SUMS').read_bytes()),'SOURCE_PIN')
    verify_host_seed(d/'host/seed')
    gens=load(d/'generations.json');rows=load(d/'model-cases.json');roster=load(d/'application-images.json')
    need(set(gens)==set(TARGETS),'GENERATION_TARGET_ROSTER')
    with tempfile.TemporaryDirectory(prefix='mcct-r008-model-') as tmp:
        engines=[]
        for c in ('gcc','clang'):
            p=Path(tmp)/(c+'.so');fast_model.build(p,c);engines.append(fast_model.Engine(p))
        need(rows==compare_models(d/'applications',engines,roster),'MODEL_CASE_REPLAY')
        def verify_target(t):
            td=d/t;g1=td/'g1';need(check_shell(g1,t)==load(td/'g1-records.json'),'G1_RECORDS')
            g=g1;expected_names=[]
            for i,e in ((2,engines[0]),(3,engines[1])):
                name='g'+str(i);expected_names.append(name);replay=model_generation(e,g,g1,t)
                need(replay==gens[t][name]==load(td/name/'records.json'),'GENERATION_REPLAY:'+t+':'+name)
                for r in replay:
                    p=td/name/(r['program']+'.elf')
                    if r['status']=='MATCH_EXACT':need(p.read_bytes()==(g1/p.name).read_bytes(),'GENERATION_BYTES')
                    else:need(not p.exists(),'UNEXPECTED_HELD_OUTPUT')
                if not all(r['status']=='MATCH_EXACT' for r in replay):break
                g=td/name
            need(set(gens[t])==set(expected_names),'GENERATION_ROSTER')
        with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(verify_target,TARGETS))
    s=qualification_summary(rows,gens);need(s==load(d/'summary.json'),'SUMMARY')
    return {'status':'PASS_REPLAY','qualification_status':s['status'],'manifest':count,'modeled_generations':s['modeled_complete_generations'],'model_overlap_cases':len(rows),'archived_native_executables_run':0,**BOUND}

def target_qualify(d,target,runner,authorized):
    """Fresh seed and two successive native target reconstructions. No archived executable execution."""
    d=require_external(d);need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');prefix,route=execution_route(target,runner);sys.setrecursionlimit(10000);d.mkdir(parents=True,exist_ok=False)
    save(d/'environment.json',{'target':target,'route':route,'platform':platform.platform(),'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),**BOUND})
    seed=d/'seed';seed.mkdir();seeds={}
    for n,ss,cfg in catalog():
        im=frontend.link([frontend.compile_module(s) for s in ss],cfg);arts,meta=emit.build(im,target);b=arts['entry.elf'];write(seed/(n+'.elf'),b,True);seeds[n]={'artifact':blob(b),'source_root':im['image_root']}
    save(d/'seed-records.json',seeds);g=seed;records={}
    for i in (1,2,3):
        new=d/('g'+str(i));shell_rebuild(g,new,target,target,runner);r=check_shell(new,target);records[new.name]=r;save(d/'reconstruction.json',records)
        if i>1:need(all((new/(n+'.elf')).read_bytes()==(g/(n+'.elf')).read_bytes() for n in STAGES),'TARGET_GENERATION_DIVERGENCE')
        g=new
    # Exercise a fresh source through the converged compiler and execute its output.
    ss,cfg,_=prior.specimen();steps=[]
    def run(n,b,expected=None,ret='rec_ru',path=None):
        p=path or g/(n+'.elf');v,detail=prior.target_observe(prefix,p,b,ret);steps.append({'stage':n,'input':blob(b),'outcome':desc(v),'process':detail});save(d/'specimen-records.json',steps)
        if expected is not None:need(v==expected,'TARGET_SPECIMEN:'+n)
        need(v['status']=='COMPUTED','TARGET_SPECIMEN_HELD:'+n);return v
    oo=[objects.raw(run('object',s,objects.object_reference(s))) for s in ss];fr=objects.frame(oo,cfg['entry']);ln=objects.raw(run('link',fr,objects.link_reference(fr)));raw=lower.request(ln,cfg,target);act=objects.raw(run('portable_lowerer',raw));pl=objects.raw(run('encoder',act,actions.reference(act)));b=objects.raw(run('finalizer',pl,plan.reference(pl)));p=write(d/'specimen.elf',b,True);run('application',b'',{'status':'COMPUTED','value':42},'u64',p)
    s={'status':'PASS_BOUNDED_TARGET_OCCURRENCE','target':target,'route':route,'generations':3,'exact_successive_image_comparisons':10,'specimen_result':42,'independent_acceptance':'NOT_ESTABLISHED',**BOUND};save(d/'summary.json',s);base.seal(d);return s
