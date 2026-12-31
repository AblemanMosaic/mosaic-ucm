"""R007 fixed, source-bound, ordinary qualification. No archived binaries run."""
import platform,sys,subprocess,struct
from pathlib import Path
from mcct_boot4 import campaign as base
from mcct_boot4r3 import model as objects
from mcct_boot4r4 import model as boot,campaign as bootstrap
from mcct_general2 import frontend as f,native,source_oracle as oracle,reference as ir
from mcct_general3 import direct
from mcct_portable5 import campaign as prior,model,emit
from mcct_portable6 import plan,campaign as p6
from mcct_portable7 import actions,campaign as p7
from . import lower
ROOT=lower.ROOT;TARGETS=lower.TARGETS;BOUND=prior.BOUND;need=base.need;save=base.save;load=base.load;blob=p6.blob;desc=p6.desc
STEP_LIMIT=3_000_000;CHAIN_LIMIT=12_000_000

def build_lowerer(d,g):
    im,_=lower.make();ss=lower.sources();cfg=lower.CONFIG;oo,fr,ln,req,elf,_=bootstrap.expected_compile(ss,cfg,im)
    actual=[]
    for s,x in zip(ss,oo):
        v=direct.run(g/'object.elf',s,'rec_ru');need(v==objects.computed(x),'LOWERER_OBJECT');actual.append(objects.raw(v))
    frame=objects.frame(actual,cfg['entry']);need(frame==fr,'LOWERER_FRAME')
    v=direct.run(g/'link.elf',frame,'rec_ru');need(v==objects.computed(ln),'LOWERER_LINK');actual=boot.request(objects.raw(v),cfg);need(actual==req,'LOWERER_REQUEST')
    v=direct.run(g/'backend.elf',actual,'rec_ru');need(v==objects.computed(elf),'LOWERER_X64_ELF');p=bootstrap.binary(d/'lowerer.elf',objects.raw(v))
    save(d/'lowerer-construction.json',{'sources':[blob(s) for s in ss],'objects':[blob(x) for x in oo],'frame':blob(fr),'linked':blob(ln),'request':blob(req),'elf':blob(elf)})
    return p

def frame_native(g,ss,cfg,cache):
    obs=[];oo=[]
    for s in ss:
        h=base.sha(s)
        if h not in cache:
            v=direct.run(g/'object.elf',s,'rec_ru');need(v==objects.object_reference(s),'NATIVE_OBJECT');cache[h]=objects.raw(v)
        oo.append(cache[h]);obs.append(blob(cache[h]))
    fr=objects.frame(oo,cfg['entry']);v=direct.run(g/'link.elf',fr,'rec_ru');need(v==objects.link_reference(fr),'NATIVE_LINK')
    return objects.raw(v),{'objects':obs,'frame':blob(fr),'linked':blob(objects.raw(v))}

def chain(progs,ss,cfg,target,expected_elf):
    # Actual outputs from each modeled stage feed the next. Python frames bytes only.
    rec=[]
    def run(name,raw):
        p=progs[name,target];v=p.run(raw,'rec_ru',max_steps=CHAIN_LIMIT,chunk=4096)
        rec.append({'stage':name,'input':blob(raw),'observation':{**v,'outcome':desc(v['outcome'])}});return v['outcome']
    obs=[]
    for s in ss:
        v=run('object',s)
        if v['status']=='MODEL_HELD':return {'status':'MODEL_RESOURCE_HELD','stages':rec}
        need(v==objects.object_reference(s),'MODEL_OBJECT');obs.append(objects.raw(v))
    fr=objects.frame(obs,cfg['entry']);v=run('link',fr)
    if v['status']=='MODEL_HELD':return {'status':'MODEL_RESOURCE_HELD','stages':rec}
    need(v==objects.link_reference(fr),'MODEL_LINK')
    raw=lower.request(objects.raw(v),cfg,target);v=run('portable_lowerer',raw)
    if v['status']=='MODEL_HELD':return {'status':'MODEL_RESOURCE_HELD','stages':rec}
    need(v['status']=='COMPUTED','MODEL_LOWER');act=objects.raw(v);v=run('encoder',act)
    if v['status']=='MODEL_HELD':return {'status':'MODEL_RESOURCE_HELD','stages':rec}
    need(v==actions.reference(act),'MODEL_ENCODE');pl=objects.raw(v);v=run('finalizer',pl)
    if v['status']=='MODEL_HELD':return {'status':'MODEL_RESOURCE_HELD','stages':rec}
    need(v==objects.computed(expected_elf),'MODEL_ELF');result=model.ProcessModel(target,objects.raw(v)).run(b'','u64',max_steps=STEP_LIMIT,chunk=17);need(result['outcome']=={'status':'COMPUTED','value':42},'MODEL_TARGET_RESULT')
    return {'status':'MATCH_BOUNDED','stages':rec,'target_execution':result}

def summary(rows,case_rows,chains,controls,cache_count):
    return {'schema':'mcct.maturity5r7.native-portable-lowering.v1','status':'PASS_BOUNDED' if all(v['status']=='MATCH_BOUNDED' for v in chains.values()) else 'PASS_BOUNDED_WITH_MODEL_HOLDS','programs':len(rows)//2,'generated_images':len(rows),'native_lowerer_observations':sum(len(r['lowerer']) for r in rows)+sum(len(r['observations']) for r in controls),'native_encoder_finalizer_pairs':len(rows),'unique_source_objects':cache_count,'application_cases':len(case_rows),'model_application_observations':sum(len(r['models']) for r in case_rows),'matches':sum(r['match'] for r in case_rows),'controls':len(controls),'modeled_source_to_target_chains':sum(v['status']=='MATCH_BOUNDED' for v in chains.values()),'modeled_chain_holds':sum(v['status']=='MODEL_RESOURCE_HELD' for v in chains.values()),'target_executions':0,'target_selfhosting':'NOT_ESTABLISHED','native_source_to_target':True,'adversarial_campaign':False,**BOUND}

def qualify(d,authorized):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','HOST');d.mkdir(parents=True,exist_ok=False);sys.setrecursionlimit(10000)
    im,src=lower.make();save(d/'environment.json',{**base.metadata(),'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'model_step_limit':STEP_LIMIT,'chain_step_limit':CHAIN_LIMIT,**BOUND})
    native_stages=p7.compile_native(d/'bootstrap');g=d/'bootstrap/generation';p=build_lowerer(d,g)
    paths={'reconstructed':p,'direct':direct.write(im,d/'direct'),'gcc':native.build(im,d/'gcc','gcc'),'clang':native.build(im,d/'clang','clang')}
    regen=d/'authoring-regeneration';subprocess.run([sys.executable,'-B',str(ROOT/'tools/render-portable-lowerer-source.py'),str(regen)],check=True,capture_output=True);need({x.name:x.read_bytes() for x in regen.glob('*.hlir')}=={x.name:x.read_bytes() for x in lower.DIR.glob('*.hlir')},'AUTHORING_REGEN')
    cache={};rows=[];ps={};imlist={}
    for name,(ss,cfg) in sorted(lower.programs().items()):
        li=f.link([f.compile_module(s) for s in ss],cfg);imlist[name]=li
        linked,obs=frame_native(g,ss,cfg,cache)
        for t in TARGETS:
            raw=lower.request(linked,cfg,t);need(raw==lower.expected_request(ss,cfg,t),'REQUEST_REFERENCE')
            actual={k:(native.run(v,raw) if k in ('gcc','clang') else direct.run(v,raw,'rec_ru')) for k,v in paths.items()}
            a=actual['reconstructed'];need(a['status']=='COMPUTED' and all(v==a for v in actual.values()),'LOWERER_DISAGREEMENT:'+name+':'+t)
            act=objects.raw(a);v=direct.run(native_stages['encoder'],act,'rec_ru');need(v==actions.reference(act) and v['status']=='COMPUTED','ENCODER:'+name);pl=objects.raw(v)
            q=direct.run(native_stages['finalizer'],pl,'rec_ru');need(q==plan.reference(pl) and q['status']=='COMPUTED','FINALIZER:'+name);elf=objects.raw(q)
            td=d/'images'/name/t;td.mkdir(parents=True);(td/'request.bin').write_bytes(raw);(td/'actions.bin').write_bytes(act);(td/'plan.bin').write_bytes(pl);(td/'entry.elf').write_bytes(elf);ps[name,t]=model.ProcessModel(t,elf)
            row={'program':name,'target':t,'source_image_root':li['image_root'],'source_to_link':obs,'request':blob(raw),'lowerer':{k:desc(v) for k,v in actual.items()},'plan':blob(pl),'elf':blob(elf),'model_structure':ps[name,t].meta};rows.append(row);save(d/'images.json',rows);print(name,t,'PASS',len(act),len(elf),flush=True)
    control_rows=[]
    for name,raw in lower.controls().items():
        exp={'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'} if name=='input-limit' else {'status':'REFUSED','reason':'REQUIRE'}
        actual={k:(native.run(v,raw) if k in ('gcc','clang') else direct.run(v,raw,'rec_ru')) for k,v in paths.items()};need(all(v==exp for v in actual.values()),'TRANSPORT:'+name)
        control_rows.append({'id':name,'input':blob(raw),'expected':exp,'observations':actual})
    save(d/'controls.json',control_rows)
    case_rows=[]
    for c in prior.roster():
        n=c['program'];li=imlist[n];ss,cfg=lower.programs()[n];exp=c['expected'];need(ir.evaluate(li,c['raw'])==oracle.execute(oracle.check_sources(ss,cfg),c['raw'])==exp,'SEMANTIC:'+c['id'])
        obs={t:ps[n,t].run(c['raw'],direct.returns(li),max_steps=STEP_LIMIT,chunk=17) for t in TARGETS};match=all(x['outcome']==exp for x in obs.values());row={'id':c['id'],'program':n,'input':blob(c['raw']),'expected':exp,'models':obs,'match':match};case_rows.append(row);save(d/'cases.json',case_rows);print(c['id'],'PASS' if match else 'HOLD',flush=True);need(match,'COMPUTATIONAL_DISAGREEMENT:'+c['id'])
    ss,cfg,_=prior.specimen();chains={}
    for t in TARGETS:
        chains[t]=chain(ps,ss,cfg,t,(d/'images/specimen'/t/'entry.elf').read_bytes());save(d/'chains.json',chains);print('chain',t,chains[t]['status'],flush=True)
    s=summary(rows,case_rows,chains,control_rows,len(cache));save(d/'summary.json',s);base.seal(d);return s

def verify(d):
    count=base.check_manifest(d);sys.setrecursionlimit(10000);need(load(d/'environment.json')['source_manifest']==blob((ROOT/'SHA256SUMS').read_bytes()),'SOURCE_PIN');im,_=lower.make();need((d/'direct/entry.elf').read_bytes()==direct.build(im)[0],'DIRECT_REGEN')
    ss=lower.sources();oo,fr,ln,req,elf,_=bootstrap.expected_compile(ss,lower.CONFIG,im);need((d/'lowerer.elf').read_bytes()==elf,'LOWERER_REGEN');need(load(d/'lowerer-construction.json')=={'sources':[blob(s) for s in ss],'objects':[blob(x) for x in oo],'frame':blob(fr),'linked':blob(ln),'request':blob(req),'elf':blob(elf)},'LOWERER_CONSTRUCTION')
    for stage in boot.STAGES:need((d/'bootstrap/generation'/(stage+'.elf')).read_bytes()==bootstrap.ref.build(boot.image(stage))[0],'FIXED_POINT')
    for n,m in [('encoder',actions),('finalizer',plan)]:need((d/'bootstrap'/(n+'.elf')).read_bytes()==bootstrap.expected_compile([m.SOURCE.read_bytes()],m.CONFIG,m.make()[0])[4],'STAGE_REGEN')
    for c in ('gcc','clang'):
        for n,s in native.emit(im).items():need((d/c/n).read_bytes()==s.encode('ascii'),'C_SOURCE_REGEN')
    need({x.name:x.read_bytes() for x in (d/'authoring-regeneration').glob('*.hlir')}=={x.name:x.read_bytes() for x in lower.DIR.glob('*.hlir')},'AUTHORING_REGEN')
    rows=load(d/'images.json');need(len(rows)==len(lower.programs())*2,'IMAGE_ROSTER');ps={};imlist={};cache=set();index=0
    for name,(ss,cfg) in sorted(lower.programs().items()):
        li=f.link([f.compile_module(s) for s in ss],cfg);imlist[name]=li;oo=[objects.raw(objects.object_reference(s)) for s in ss];cache.update(base.sha(s) for s in ss);fr=objects.frame(oo,cfg['entry']);ln=objects.raw(objects.link_reference(fr));obs={'objects':[blob(x) for x in oo],'frame':blob(fr),'linked':blob(ln)}
        for t in TARGETS:
            row=rows[index];index+=1;td=d/'images'/name/t;raw=lower.request(ln,cfg,t);act=(td/'actions.bin').read_bytes();p=(td/'plan.bin').read_bytes();e=(td/'entry.elf').read_bytes()
            need((td/'request.bin').read_bytes()==raw and actions.reference(act)==objects.computed(p) and plan.reference(p)==objects.computed(e),'ACTION_PLAN_ELF_REPLAY:'+name)
            ps[name,t]=model.ProcessModel(t,e);exp={'program':name,'target':t,'source_image_root':li['image_root'],'source_to_link':obs,'request':blob(raw),'lowerer':{k:desc(objects.computed(act)) for k in ('reconstructed','direct','gcc','clang')},'plan':blob(p),'elf':blob(e),'model_structure':ps[name,t].meta};need(row==exp,'IMAGE_RECORD')
    case_rows=load(d/'cases.json');roster=prior.roster();need(len(case_rows)==len(roster),'CASE_ROSTER')
    for c,row in zip(roster,case_rows):
        n=c['program'];li=imlist[n];ss,cfg=lower.programs()[n];exp=c['expected'];need(ir.evaluate(li,c['raw'])==oracle.execute(oracle.check_sources(ss,cfg),c['raw'])==exp,'SEMANTIC_REPLAY');obs={t:ps[n,t].run(c['raw'],direct.returns(li),max_steps=STEP_LIMIT,chunk=17) for t in TARGETS};need(row=={'id':c['id'],'program':n,'input':blob(c['raw']),'expected':exp,'models':obs,'match':True} and all(x['outcome']==exp for x in obs.values()),'CASE_REPLAY')
    controls=load(d/'controls.json');need(len(controls)==len(lower.controls()),'CONTROL_ROSTER')
    for (n,raw),r in zip(lower.controls().items(),controls):
        exp={'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'} if n=='input-limit' else {'status':'REFUSED','reason':'REQUIRE'};need(r=={'id':n,'input':blob(raw),'expected':exp,'observations':{k:exp for k in ('reconstructed','direct','gcc','clang')}},'CONTROL_RECORD')
    ss,cfg,_=prior.specimen();chains={t:chain(ps,ss,cfg,t,(d/'images/specimen'/t/'entry.elf').read_bytes()) for t in TARGETS};need(chains==load(d/'chains.json'),'CHAIN_REPLAY');s=summary(rows,case_rows,chains,controls,len(cache));need(s==load(d/'summary.json'),'SUMMARY');return {'status':'PASS','manifest':count,'image_replay':len(rows),'case_replay':len(case_rows),'chains':len(chains),'archived_executables_run':0,'native_observations_reexecuted':False,**BOUND}
