"""Fixed R006 fixture qualification. Passive replay never runs archived native code."""
import sys,platform,subprocess,zipfile
from pathlib import Path
from mcct_boot4 import campaign as base
from mcct_boot4r4 import campaign as bootstrap,model as boot
from mcct_boot4r3 import model as objects
from mcct_general2 import native,reference as ir,source_oracle as oracle
from mcct_general3 import direct
from mcct_portable5 import campaign as prior,emit,model
from mcct_portable6 import plan,campaign as prev
from . import actions as a
ROOT=a.ROOT; BOUND=prior.BOUND; TARGETS=prior.TARGETS; STEP_LIMIT=12_000_000
need=base.need;save=base.save;load=base.load;sha=base.sha;blob=prev.blob;desc=prev.desc
INTERP_PROGRAMS={'specimen','record_heap'}
MODEL_PROGRAMS={'specimen'}
MODEL_CONTROLS={'arm-constant-branch','rv-constant-branch','bad-op','branch-range'}

def cases():
    images=prior.images();images['specimen']=(prior.specimen()[2],None);images['finalizer']=(plan.make()[0],None);images['encoder']=a.make()
    for name,(im,_) in sorted(images.items()):
        for target in TARGETS:
            raw=a.lower(im,target);expected=a.reference(raw);need(expected['status']=='COMPUTED','ACTION_REFERENCE:'+name)
            old=plan.lower(im,target);need(bytes.fromhex(expected['output_hex'])==old,'INHERITED_PLAN:'+name)
            art,_=emit.build(im,target);elf=art['entry.elf'];need(plan.reference(old)==objects.computed(elf),'INHERITED_IMAGE:'+name)
            yield name+'-'+target,raw,expected,elf,name,target,name in INTERP_PROGRAMS,name in MODEL_PROGRAMS
    for name,raw in a.controls().items():yield 'wire-'+name,raw,a.reference(raw),None,None,None,True,name in MODEL_CONTROLS

def compile_native(d):
    bootstrap.build_seed(d/'seed',False);g=d/'generation'
    r=subprocess.run(['sh',str(ROOT/'tools/hlir-native-rebuild.sh'),'--authorize-fixture-execution',str(d/'seed'),str(g)],capture_output=True,timeout=90)
    save(d/'rebuild.json',{'returncode':r.returncode,'stdout':r.stdout.decode(),'stderr':r.stderr.decode()});need(r.returncode==0,'NATIVE_REBUILD')
    fixed={}
    for stage in boot.STAGES:
        ex,_=bootstrap.ref.build(boot.image(stage));b=(g/(stage+'.elf')).read_bytes();need(b==ex,'FIXED_POINT');fixed[stage]=blob(b)
    rec={};paths={}
    for name,mod in [('encoder',a),('finalizer',plan)]:
        im,_=mod.make();src=mod.SOURCE.read_bytes();cfg=mod.CONFIG;o,fr,l,req,elf,_=bootstrap.expected_compile([src],cfg,im)
        v=direct.run(g/'object.elf',src,'rec_ru');need(v==objects.computed(o[0]),'OBJECT:'+name);actual=objects.frame([objects.raw(v)],cfg['entry']);need(actual==fr,'FRAME')
        v=direct.run(g/'link.elf',actual,'rec_ru');need(v==objects.computed(l),'LINK:'+name);actual=boot.request(objects.raw(v),cfg);need(actual==req,'REQUEST')
        v=direct.run(g/'backend.elf',actual,'rec_ru');need(v==objects.computed(elf),'BACKEND:'+name);paths[name]=bootstrap.binary(d/(name+'.elf'),objects.raw(v))
        rec[name]={'source':blob(src),'object':blob(o[0]),'frame':blob(fr),'linked':blob(l),'request':blob(req),'elf':blob(elf)}
    save(d/'construction.json',{'fixed_points':fixed,'stages':rec});return paths

def predecessor_rows(path):
    if path is None:return None
    with zipfile.ZipFile(path) as z:
        names=z.namelist();manifest={n:h for h,n in (s.split('  ',1) for s in z.read('SHA256SUMS').decode().splitlines())}
        need(len(names)==len(set(names))==len(manifest)+1 and set(names)==set(manifest)|{'SHA256SUMS'},'PREDECESSOR_INVENTORY')
        need(all(sha(z.read(n))==h for n,h in manifest.items()),'PREDECESSOR_DIGESTS')
        import json
        rows=json.loads(z.read('cases.json'));return {r['id']:r['expected'] for r in rows if r['program'] is not None and r['match'] is True}

def model_observations(ps,fs,raw,ex,elf,name,target):
    obs={}
    for host,p in ps.items():
        v=p.run(raw,'rec_ru',max_steps=STEP_LIMIT,chunk=4096);out=v['outcome'];row={'encoder':{**v,'outcome':desc(out)}}
        need(out==ex,'MODEL_ENCODER:'+host)
        if name=='specimen':
            q=fs[host].run(objects.raw(out),'rec_ru',max_steps=STEP_LIMIT,chunk=4096);need(q['outcome']==objects.computed(elf),'MODEL_FINALIZER:'+host)
            # Only source-bound specimen outputs are executed in the instruction model.
            result=model.ProcessModel(target,objects.raw(q['outcome'])).run(b'','u64',max_steps=STEP_LIMIT,chunk=17)
            need(result['outcome']=={'status':'COMPUTED','value':42},'MODEL_SPECIMEN')
            row['finalizer']={**q,'outcome':desc(q['outcome'])};row['specimen']=result
        obs[host]=row
    return obs

def summary(rows):
    return {'schema':'mcct.maturity5r6.native-portable-encoding.v1','status':'PASS_BOUNDED' if all(r['match'] for r in rows) else 'HELD_WITNESS_DISAGREEMENT','cases':len(rows),'matches':sum(r['match'] for r in rows),'application_images':sum(r['program'] is not None for r in rows),'predecessor_images':sum(r['predecessor_match'] is True for r in rows),'wire_controls':sum(r['program'] is None for r in rows),'native_encoder_observations':sum(len(r['native']) for r in rows),'native_finalization_observations':sum(r['finalizer'] is not None for r in rows),'interpreter_observations':sum(len(r['interpreters']) for r in rows),'model_encoder_observations':sum(len(r['models']) for r in rows),'model_finalizer_observations':sum('finalizer' in v for r in rows for v in r['models'].values()),'model_specimen_observations':sum('specimen' in v for r in rows for v in r['models'].values()),'target_executions':0,'target_selfhosting':'NOT_ESTABLISHED','hosted_semantic_to_action_lowering':True,'native_action_to_elf':True,'adversarial_campaign':False,**BOUND}

def qualify(d,authorized,predecessor=None):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','HOST');d.mkdir(parents=True,exist_ok=False);sys.setrecursionlimit(10000)
    im,src=a.make();fi,_=plan.make();env=base.metadata();env.update(source_manifest=blob((ROOT/'SHA256SUMS').read_bytes()),model_step_limit=STEP_LIMIT,**BOUND);save(d/'environment.json',env)
    reconstructed=compile_native(d);paths={'reconstructed':reconstructed['encoder'],'direct':direct.write(im,d/'direct'),'gcc':native.build(im,d/'gcc','gcc'),'clang':native.build(im,d/'clang','clang')}
    ps={};fs={}
    for t in TARGETS:
        ps[t]=prior.artifact(d/'portable-encoder'/t,im,t,True)[0];fs[t]=prior.artifact(d/'portable-finalizer'/t,fi,t,True)[0]
    old=predecessor_rows(predecessor)
    if old is not None:save(d/'predecessor.json',{'archive':blob(Path(predecessor).read_bytes())})
    rows=[]
    for id,raw,ex,elf,name,target,interp,modeled in cases():
        expected=desc(ex);actual={k:(native.run(p,raw) if k in ('gcc','clang') else direct.run(p,raw,'rec_ru')) for k,p in paths.items()};observations={k:desc(v) for k,v in actual.items()}
        interpreted={'source':desc(oracle.execute(src,raw)),'checked_ir':desc(ir.evaluate(im,raw))} if interp else {}
        final=None;oldmatch=None
        if name is not None and actual['reconstructed']['status']=='COMPUTED':
            # Actual native output crosses the boundary, not the reference plan.
            out=direct.run(reconstructed['finalizer'],objects.raw(actual['reconstructed']),'rec_ru');final=desc(out);need(out==objects.computed(elf),'NATIVE_FINALIZER:'+id)
            td=d/'images'/id;td.mkdir(parents=True);(td/'actions.bin').write_bytes(raw);(td/'plan.bin').write_bytes(objects.raw(actual['reconstructed']));(td/'entry.elf').write_bytes(objects.raw(out))
            if old is not None and name!='encoder':oldmatch=old.get(id)==final;need(oldmatch,'PREDECESSOR_IMAGE:'+id)
        models=model_observations(ps,fs,raw,ex,elf,name,target) if modeled else {}
        match=all(v==ex for v in actual.values()) and all(v==expected for v in interpreted.values()) and (name is None or final==desc(objects.computed(elf))) and oldmatch is not False
        row={'id':id,'program':name,'target':target,'input':blob(raw),'expected':expected,'native':observations,'interpreters':interpreted,'finalizer':final,'models':models,'predecessor_match':oldmatch,'match':match};rows.append(row);save(d/'cases.json',rows);print(id,'PASS' if match else 'HOLD',flush=True)
        if not match:save(d/'hold.json',row);base.seal(d);raise ValueError('WITNESS_DISAGREEMENT:'+id)
    s=summary(rows);save(d/'summary.json',s);base.seal(d);return s

def verify(d,predecessor=None):
    count=base.check_manifest(d);sys.setrecursionlimit(10000);im,src=a.make();fi,_=plan.make();need(load(d/'environment.json')['source_manifest']==blob((ROOT/'SHA256SUMS').read_bytes()),'SOURCE_MANIFEST')
    need((d/'direct/entry.elf').read_bytes()==direct.build(im)[0],'DIRECT_REGEN');rec={};fixed={}
    for stage in boot.STAGES:
        ex,_=bootstrap.ref.build(boot.image(stage));need((d/'generation'/(stage+'.elf')).read_bytes()==ex,'FIXED_POINT_REGEN');fixed[stage]=blob(ex)
    for name,mod in [('encoder',a),('finalizer',plan)]:
        image,_=mod.make();s=mod.SOURCE.read_bytes();o,fr,l,req,elf,_=bootstrap.expected_compile([s],mod.CONFIG,image);need((d/(name+'.elf')).read_bytes()==elf,'NATIVE_REGEN:'+name);rec[name]={'source':blob(s),'object':blob(o[0]),'frame':blob(fr),'linked':blob(l),'request':blob(req),'elf':blob(elf)}
    need(load(d/'construction.json')=={'fixed_points':fixed,'stages':rec},'CONSTRUCTION')
    for compiler in ('gcc','clang'):
        for n,s in native.emit(im).items():need((d/compiler/n).read_bytes()==s.encode('ascii'),'C_SOURCE_REGEN')
    ps={};fs={}
    for t in TARGETS:
        for name,image,dest in [('encoder',im,ps),('finalizer',fi,fs)]:
            art,_=emit.build(image,t);td=d/('portable-'+name)/t;need(all((td/n).read_bytes()==b for n,b in art.items()),'PORTABLE_REGEN');dest[t]=model.ProcessModel(t,art['entry.elf']);need(prior.section_text((td/'assembler.o').read_bytes(),t)==dest[t].code,'ASSEMBLER_REPLAY')
    old=predecessor_rows(predecessor);need((d/'predecessor.json').exists()==(old is not None),'PREDECESSOR_PRESENCE')
    if old is not None:need(load(d/'predecessor.json')['archive']==blob(Path(predecessor).read_bytes()),'PREDECESSOR_PIN')
    rows=load(d/'cases.json');i=0
    for id,raw,ex,elf,name,target,interp,modeled in cases():
        expected=desc(ex);r=rows[i];i+=1;need(r['id']==id and r['program']==name and r['target']==target and r['input']==blob(raw) and r['expected']==expected,'CASE_IDENTITY');need(r['native']=={k:expected for k in ('reconstructed','direct','gcc','clang')},'STORED_NATIVE_ENCODER')
        inter={'source':desc(oracle.execute(src,raw)),'checked_ir':desc(ir.evaluate(im,raw))} if interp else {};need(inter==r['interpreters'] and all(v==expected for v in inter.values()),'INTERPRETER_REPLAY')
        final=desc(objects.computed(elf)) if name is not None else None;need(r['finalizer']==final,'STORED_FINALIZER')
        if name is not None:
            td=d/'images'/id;need((td/'actions.bin').read_bytes()==raw and (td/'plan.bin').read_bytes()==objects.raw(ex) and (td/'entry.elf').read_bytes()==elf,'IMAGE_REGEN:'+id)
        oldmatch=old.get(id)==final if old is not None and name not in (None,'encoder') else None;need(oldmatch==r['predecessor_match'] and oldmatch is not False,'PREDECESSOR_MATCH')
        obs=model_observations(ps,fs,raw,ex,elf,name,target) if modeled else {};need(obs==r['models'] and r['match'] is True,'MODELED_REPLAY')
    need(i==len(rows) and summary(rows)==load(d/'summary.json'),'SUMMARY');return {'status':'PASS','cases':i,'manifest_entries':count,'images_regenerated':sum(r['program'] is not None for r in rows),'archived_executables_run':0,'native_occurrence_reexecution':False,**BOUND}
