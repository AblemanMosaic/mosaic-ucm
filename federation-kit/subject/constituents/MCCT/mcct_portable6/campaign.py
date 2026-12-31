"""Native finalization qualification; only fixed source-bound scratch programs are run."""
import sys,platform,subprocess,zipfile
from pathlib import Path
from mcct_boot4 import campaign as base
from mcct_boot4r4 import campaign as bootstrap,model as boot
from mcct_boot4r3 import model as objects
from mcct_general2 import native,reference as ir,source_oracle as oracle
from mcct_general3 import direct
from mcct_portable5 import campaign as prior,emit,model
from . import plan
ROOT=plan.ROOT; BOUND=prior.BOUND
need=base.need;save=base.save;load=base.load;sha=base.sha
MODELS=('aarch64','riscv64'); STEP_LIMIT=12_000_000

def blob(raw):return {'bytes':len(raw),'sha256':sha(raw)}
def desc(out):return {'status':'COMPUTED',**blob(bytes.fromhex(out['output_hex']))} if out['status']=='COMPUTED' else out

def cases():
    im=prior.images();im['specimen']=(prior.specimen()[2],None);im['finalizer']=(plan.make()[0],None)
    for name,(image,_) in sorted(im.items()):
        for target in MODELS:
            raw=plan.lower(image,target);a,m=emit.build(image,target);expected=plan.reference(raw);need(expected=={'status':'COMPUTED','output_hex':a['entry.elf'].hex()},'HOSTED_REFERENCE:'+name)
            yield name+'-'+target,raw,expected,name,target,name in ('specimen','finalizer')
    for name,raw in plan.controls().items():yield 'wire-'+name,raw,plan.reference(raw),None,None,name in ('arm-forward-back','rv-forward-back','wrong-template','rv-overlap','input-limit')

def compile_native(d,im):
    # Rebuild all three compiler stages freshly, then use them to construct the finalizer.
    seeds=bootstrap.build_seed(d/'seed',False)['direct']; g=d/'generation'
    r=subprocess.run(['sh',str(ROOT/'tools/hlir-native-rebuild.sh'),'--authorize-fixture-execution',str(d/'seed'),str(g)],capture_output=True,timeout=90)
    save(d/'rebuild.json',{'returncode':r.returncode,'stdout':r.stdout.decode(),'stderr':r.stderr.decode()});need(r.returncode==0,'NATIVE_REBUILD')
    for stage in boot.STAGES:
        expected,_=bootstrap.ref.build(boot.image(stage));need((g/(stage+'.elf')).read_bytes()==expected,'FIXED_POINT')
    src=plan.SOURCE.read_bytes();o,fr,l,req,elf,_=bootstrap.expected_compile([src],plan.CONFIG,im)
    v=direct.run(g/'object.elf',src,'rec_ru');need(v==objects.computed(o[0]),'OBJECT');actual=objects.frame([bytes.fromhex(v['output_hex'])],plan.CONFIG['entry']);need(actual==fr,'FRAME')
    v=direct.run(g/'link.elf',actual,'rec_ru');need(v==objects.computed(l),'LINK');actual=boot.request(bytes.fromhex(v['output_hex']),plan.CONFIG);need(actual==req,'REQUEST')
    v=direct.run(g/'backend.elf',actual,'rec_ru');need(v==objects.computed(elf),'BACKEND');p=bootstrap.binary(d/'finalizer.elf',bytes.fromhex(v['output_hex']))
    save(d/'construction.json',{'source':blob(src),'object':blob(o[0]),'frame':blob(fr),'linked':blob(l),'request':blob(req),'finalizer':blob(elf),'fixed_points':{stage:blob((g/(stage+'.elf')).read_bytes()) for stage in boot.STAGES}})
    return p

def summary(rows):
    return {'schema':'mcct.maturity5r5.native-portable-finalization.v1','status':'PASS_BOUNDED' if all(r['match'] for r in rows) else 'HELD_WITNESS_DISAGREEMENT','cases':len(rows),'matches':sum(r['match'] for r in rows),'inherited_images':sum(r['program'] not in (None,'finalizer','specimen') for r in rows),'new_images':sum(r['program'] in ('finalizer','specimen') for r in rows),'wire_controls':sum(r['program'] is None for r in rows),'native_host_observations':sum(len(r['native']) for r in rows),'interpreter_observations':sum(len(r['interpreters']) for r in rows),'model_observations':sum(len(r['models']) for r in rows),'self_image_model_matches':sum(len(r['models']) for r in rows if r['program']=='finalizer'),'predecessor_image_matches':sum(r['predecessor_match'] is True for r in rows),'target_executions':0,'target_selfhosting':'NOT_ESTABLISHED','hosted_instruction_selection':True,'adversarial_campaign':False,**BOUND}

def qualify(d,authorized,predecessor=None):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','HOST');d.mkdir(parents=True,exist_ok=False)
    sys.setrecursionlimit(10000);im,src=plan.make();env=base.metadata();env.update(source_manifest=blob((ROOT/'SHA256SUMS').read_bytes()),model_step_limit=STEP_LIMIT,**BOUND);save(d/'environment.json',env)
    p=compile_native(d,im);paths={'reconstructed':p,'direct':direct.write(im,d/'direct'),'gcc':native.build(im,d/'gcc','gcc'),'clang':native.build(im,d/'clang','clang')}
    ps={}
    for t in MODELS:ps[t]=prior.artifact(d/'finalizer'/t,im,t,True)[0]
    archive=zipfile.ZipFile(predecessor) if predecessor else None
    if archive:
        save(d/'predecessor.json',{'archive':blob(Path(predecessor).read_bytes())})
        manifest={n:h for h,n in (line.split('  ',1) for line in archive.read('SHA256SUMS').decode().splitlines())};need(len(manifest)==len(archive.namelist())-1,'PREDECESSOR_INVENTORY')
        need(set(manifest)==set(archive.namelist())-{'SHA256SUMS'} and all(sha(archive.read(n))==h for n,h in manifest.items()),'PREDECESSOR_MANIFEST')
    rows=[]
    for id,raw,ex,name,target,modeled in cases():
        expected=desc(ex);obs={k:desc(native.run(v,raw) if k in ('gcc','clang') else direct.run(v,raw,'rec_ru')) for k,v in paths.items()}
        interpreted={'source':desc(oracle.execute(src,raw)),'checked_ir':desc(ir.evaluate(im,raw))}
        models={}
        if modeled:
            for t,proc in ps.items():
                v=proc.run(raw,'rec_ru',max_steps=STEP_LIMIT,chunk=4096);models[t]={**v,'outcome':desc(v['outcome'])}
        old=None
        if archive and name not in (None,'finalizer','specimen'):
            old=archive.read('programs/'+name+'/'+target+'/entry.elf')==bytes.fromhex(ex['output_hex'])
        match=all(v==expected for v in [*obs.values(),*interpreted.values(),*(x['outcome'] for x in models.values())]) and old is not False
        row={'id':id,'program':name,'target':target,'input':blob(raw),'expected':expected,'native':obs,'interpreters':interpreted,'models':models,'predecessor_match':old,'match':match};rows.append(row);save(d/'cases.json',rows)
        print(id,'PASS' if match else 'HOLD',flush=True);need(match,'WITNESS_DISAGREEMENT:'+id)
    if archive:archive.close()
    s=summary(rows);save(d/'summary.json',s);base.seal(d);return s

def verify(d,predecessor=None):
    base.check_manifest(d);sys.setrecursionlimit(10000);im,src=plan.make();need(load(d/'environment.json')['source_manifest']==blob((ROOT/'SHA256SUMS').read_bytes()),'SOURCE_MANIFEST')
    expected=bootstrap.expected_compile([plan.SOURCE.read_bytes()],plan.CONFIG,im);need((d/'finalizer.elf').read_bytes()==expected[4],'NATIVE_FINALIZER_REGEN');need((d/'direct/entry.elf').read_bytes()==direct.build(im)[0],'DIRECT_REGEN')
    for stage in boot.STAGES:need((d/'generation'/(stage+'.elf')).read_bytes()==bootstrap.ref.build(boot.image(stage))[0],'FIXED_POINT_REGEN')
    for compiler in ('gcc','clang'):
        for name,source in native.emit(im).items():need((d/compiler/name).read_bytes()==source.encode('ascii'),'C_SOURCE_REGEN')
    ps={}
    for t in MODELS:
        a,m=emit.build(im,t);td=d/'finalizer'/t;need(all((td/n).read_bytes()==b for n,b in a.items()),'PORTABLE_FINALIZER_REGEN');ps[t]=model.ProcessModel(t,a['entry.elf']);need(prior.section_text((td/'assembler.o').read_bytes(),t)==ps[t].code,'ASSEMBLER_BYTES')
    archive=zipfile.ZipFile(predecessor) if predecessor else None
    need((d/'predecessor.json').exists()==(archive is not None),'PREDECESSOR_PRESENCE')
    if archive:need(load(d/'predecessor.json')['archive']==blob(Path(predecessor).read_bytes()),'PREDECESSOR_PIN')
    rows=load(d/'cases.json');i=0
    for id,raw,ex,name,target,modeled in cases():
        row=rows[i];i+=1;expected=desc(ex);need(row['id']==id and row['program']==name and row['target']==target and row['input']==blob(raw) and row['expected']==expected,'CASE_IDENTITY')
        need(row['native']=={k:expected for k in ('reconstructed','direct','gcc','clang')},'STORED_NATIVE_OUTCOMES')
        need(row['interpreters']=={'source':desc(oracle.execute(src,raw)),'checked_ir':desc(ir.evaluate(im,raw))}=={'source':expected,'checked_ir':expected},'INTERPRETER_REPLAY')
        observations={}
        if modeled:
            for t,p in ps.items():
                v=p.run(raw,'rec_ru',max_steps=STEP_LIMIT,chunk=4096);observations[t]={**v,'outcome':desc(v['outcome'])}
        need(observations==row['models'] and all(v['outcome']==expected for v in observations.values()),'MODEL_REPLAY')
        old=None
        if archive and name not in (None,'specimen','finalizer'):old=archive.read('programs/'+name+'/'+target+'/entry.elf')==bytes.fromhex(ex['output_hex'])
        need(old==row['predecessor_match'] and old is not False and row['match'] is True,'PREDECESSOR_MATCH')
    if archive:archive.close()
    need(i==len(rows) and summary(rows)==load(d/'summary.json'),'SUMMARY')
    return {'status':'PASS','cases':i,'archived_executables_run':0,'native_occurrence_reexecution':False,**BOUND}
