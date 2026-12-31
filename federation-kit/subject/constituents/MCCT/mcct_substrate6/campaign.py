"""Native substrate R001 qualification and passive source-bound replay."""
import hashlib, json, os, platform, subprocess, sys, tempfile, zipfile
from pathlib import Path
from mcct_boot4 import campaign as base
from mcct_boot4r3 import model as obj
from mcct_boot4r4 import campaign as boot,model as bm
from mcct_general2 import frontend as f, native, reference as ir, source_oracle as oracle
from mcct_general3 import direct
from mcct_general4 import knowledge as k
from mcct_portable7 import campaign as p7, actions
from mcct_portable8 import campaign as p8,lower
from mcct_portable6 import plan
from mcct_portable9 import fast_model
from mosaic_mcct.selfhost3.api import seed
from mosaic_mcct.selfhost.campaign import native_run
from mosaic_mcct.substrate1.api import source as source1,pack_projection,decode_result,STATUS
from mosaic_mcct.substrate2.api import source as source2,decode_rsc
from . import model as m
ROOT=m.ROOT;need=m.need;save=base.save;load=base.load;sha=base.sha
LANES=('reconstructed','direct','gcc','clang')
TARGETS=('aarch64','riscv64')
STANDING=m.BOUND

def blob(b):return {'bytes':len(b),'sha256':sha(b)}
def braw(v):need(v['status']=='COMPUTED','COMPUTATION_REQUIRED');return bytes.fromhex(v['output_hex'])
def external(p):
    p=Path(p).resolve();need(p!=ROOT and ROOT not in p.parents,'OUTPUT_OUTSIDE_SOURCE');return p

def donor(supp):
    """Extract only source from exact pinned supplementary kit. No receipt material."""
    supp=Path(supp);need(sha(supp.read_bytes())==k.j.PIN,'SUPPLEMENTARY_PIN');prefix='supplementary-r001/ucm-r049-kit/'
    with tempfile.TemporaryDirectory(prefix='mcct-t6r1-') as tmp:
        d=Path(tmp);src=d/'src';src.mkdir()
        with zipfile.ZipFile(supp) as z:
            manifest=z.read(prefix+'KIT-MANIFEST.json');need(sha(manifest)==k.KIT_PIN,'KIT_PIN');rows=json.loads(manifest)['members'];paths=k.extract_prefix(z,prefix+'src/',src)
            expected={x['path'][4:]:(x['sha256'],x['bytes']) for x in rows if x['path'].startswith('src/')};need(paths==set(expected) and all((sha((src/n).read_bytes()),(src/n).stat().st_size)==v for n,v in expected.items()),'DONOR_SOURCE_INVENTORY')
        env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C','PYTHONPATH':str(src)+os.pathsep+str(ROOT)}
        p=subprocess.run([sys.executable,'-B','-m','mcct_substrate6.donor'],cwd=d,capture_output=True,env=env,timeout=120)
        need(p.returncode==0,'DONOR_FAILURE:'+p.stderr.decode(errors='replace')[-2000:]);return {'archive_sha256':k.j.PIN,'kit_manifest_sha256':k.KIT_PIN,'verified_source_files':len(paths),'native_core_sha256':sha((src/'ucm/native_core.py').read_bytes()),'realization_sha256':sha((src/'ucm/realization.py').read_bytes()),'records':json.loads(p.stdout)}

def legacy_build(d):
    d.mkdir();s=seed('compact');p=boot.binary(d/'seed.elf',s['elf']);rc,elf=native_run(p,s['source']);need(rc==0,'ARENA_SEED');g=boot.binary(d/'compiler.elf',elf);need(native_run(g,s['source'])==(0,elf),'ARENA_FIXED_POINT');need(sha(elf)=='2d293af420c5c153a46b0c653f9fa7b4addb94e565aa95fa510abdf09072037f','ARENA_PIN')
    paths={}
    for n,src in [('vm',source1('ucl_native_i64')),('rsc',source2('rsc'))]:
        r,b=native_run(g,src);need(r==0,'ARENA_COMPONENT');paths[n]=boot.binary(d/(n+'.elf'),b)
    return paths

def legacy_compare(c,record,paths):
    obs=[];expected=braw(c['expected']);raws=[m.decode_vm(expected)] if c['kind']=='vm' else [m.decode_co(c['raw'],expected)[n] for n in ('baseline','candidate')]
    for row,v in zip(record['vm'],raws):
        projection=bytes.fromhex(row['projection_hex']);h=sha(projection);rc,b=native_run(paths['vm'],pack_projection(projection,h));need(rc==0,'ARENA_VM_ENVELOPE:'+c['id']);actual=decode_result(b,h);actual.pop('authority_effect',None)
        exp={'status':'PASS','result_i64':v[1],'steps':v[2],'program_sha256':h} if v[0]==0 else {'status':'REFUSED','reason':STATUS[v[0]]};need(actual==exp,'ARENA_VM_DIVERGENCE:'+c['id']);obs.append(actual)
    r={'vm':obs}
    if 'rsc' in record:
        rec=record['rsc'];rc,b=native_run(paths['rsc'],bytes.fromhex(rec['wire_hex']));need(rc==0,'ARENA_RSC_ENVELOPE');actual=decode_rsc(b,rec['contract'],rec['rows']);need(actual==rec['expected'],'ARENA_RSC_DIVERGENCE');r['rsc']=actual
    return r

def build_native(d,im):
    d.mkdir();ps=p7.compile_native(d/'bootstrap');g=d/'bootstrap/generation';p=p8.build_lowerer(d,g);linked,obs=p8.frame_native(g,m.sources(),m.CONFIG,{})
    req=bm.request(linked,m.CONFIG);v=direct.run(g/'backend.elf',req,'rec_ru');elf=braw(v);need(elf==boot.ref.build(im)[0],'X64_BACKEND_REFERENCE');entry=boot.binary(d/'entry.elf',elf)
    rec={'source_to_link':obs,'x64_request':blob(req),'x64_elf':blob(elf),'portable':{}}
    for t in TARGETS:
        request=lower.request(linked,m.CONFIG,t);need(request==lower.expected_request(m.sources(),m.CONFIG,t),'PORTABLE_REQUEST_REFERENCE');act=braw(direct.run(p,request,'rec_ru'));pl=braw(direct.run(ps['encoder'],act,'rec_ru'));need(actions.reference(act)==m.computed(pl),'ENCODER_REFERENCE');binary=braw(direct.run(ps['finalizer'],pl,'rec_ru'));need(plan.reference(pl)==m.computed(binary),'FINALIZER_REFERENCE')
        td=d/t;td.mkdir();(td/'request.bin').write_bytes(request);(td/'actions.bin').write_bytes(act);(td/'plan.bin').write_bytes(pl);boot.binary(td/'entry.elf',binary);rec['portable'][t]={n:blob(b) for n,b in [('request',request),('actions',act),('plan',pl),('elf',binary)]}
    save(d/'construction.json',rec);return entry

def subject(im,donor_rec,rows):
    return {'schema':'mcct.maturity6r1.subject.v1','source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'image_root':im['image_root'],'donor':{n:v for n,v in donor_rec.items() if n!='records'},'case_roster':[{'id':r['id'],'input':r['input'],'expected':r['expected']} for r in rows],**STANDING}

def summary(rows,dr):
    co=[m.decode_co(c['raw'],braw(c['expected'])) for c in m.roster() if c['kind']=='co'];choice=[c['choice'] for c in co]
    return {'schema':'mcct.maturity6r1.summary.v1','status':'PASS_BOUNDED' if all(r['match'] for r in rows) else 'HELD_WITNESS_DISAGREEMENT','cases':len(rows),'matched':sum(r['match'] for r in rows),'vm_cases':sum(r['kind']=='vm' for r in rows),'coordinator_cases':sum(r['kind']=='co' for r in rows),'wire_cases':sum(r['kind']=='wire' for r in rows),'native_observations':sum(len(r['native']) for r in rows),'interpreter_observations':sum(len(r['interpret']) for r in rows),'portable_model_observations':sum(len(r['models']) for r in rows),'r049_vm_observations':sum(len(r['vm']) for r in dr['records'].values()),'r049_rsc_observations':sum('rsc' in r for r in dr['records'].values()),'legacy_vm_observations':sum(len(r.get('legacy',{}).get('vm',[])) for r in rows),'legacy_rsc_observations':sum('rsc' in r.get('legacy',{}) for r in rows),'candidate_selected':choice.count(2),'baseline_selected':choice.count(1),'no_selection':choice.count(0),'compute_fixture_denied':sum(c['baseline'][0]==10 for c in co),'fixture_staged':sum(c['fixture_stage'] for c in co),'target_native_executions':0,'full_substrate_native':'NOT_ESTABLISHED','cgre_occurrences':0,'ugk_occurrences':0,**STANDING}

def qualify(d,supp,authorized):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');d=external(d);d.mkdir(parents=True,exist_ok=False);sys.setrecursionlimit(10000)
    save(d/'environment.json',base.metadata());im,src=m.make();save(d/'image.json',im);dr=donor(supp);save(d/'donor.json',dr);print('r049 source witness',len(dr['records']),flush=True)
    paths={'direct':direct.write(im,d/'direct'),'gcc':native.build(im,d/'gcc','gcc'),'clang':native.build(im,d/'clang','clang'),'reconstructed':build_native(d/'native',im)}
    lp=legacy_build(d/'legacy');print('fresh compiler and legacy components ready',flush=True)
    # New library built from R008 source, not loaded from earlier evidence.
    lib=d/'model.so';save(d/'model-build.json',fast_model.build(lib,'gcc'));eng=fast_model.Engine(lib);models={t:eng.process(t,(d/'native'/t/'entry.elf').read_bytes()) for t in TARGETS}
    rows=[]
    for c in m.roster():
        raw=c['raw'];exp=c['expected'];need(m.reference(raw)==exp,'REFERENCE_FIXTURE:'+c['id'])
        obs={n:(native.run(paths[n],raw) if n in ('gcc','clang') else direct.run(paths[n],raw,'rec_ru')) for n in LANES}
        it={'source':oracle.execute(src,raw),'ir':ir.evaluate(im,raw)} if c['interpret'] else {}
        mo={t:models[t].run(raw,'rec_ru',max_steps=100_000_000,chunk=4096) for t in TARGETS} if c['interpret'] else {}
        match=all(v==exp for v in [*obs.values(),*it.values(),*(r['outcome'] for r in mo.values())])
        row={'id':c['id'],'kind':c['kind'],'input':blob(raw),'expected':exp,'native':obs,'interpret':it,'models':mo,'match':match}
        if c['id'] in dr['records']:row['legacy']=legacy_compare(c,dr['records'][c['id']],lp)
        rows.append(row)
        if not match:
            save(d/'cases.json',rows);save(d/'hold.json',{'id':c['id'],'raw_hex':raw.hex(),'row':row});base.seal(d);raise ValueError('WITNESS_DISAGREEMENT:'+c['id'])
        if len(rows)%100==0 or c['kind']!='vm':print(len(rows),c['id'],'PASS',flush=True)
    save(d/'cases.json',rows);s=summary(rows,dr);save(d/'summary.json',s);sub=subject(im,dr,rows);sr=f.root('MCCT.T6R1.SUBJECT.V1',sub);corr={'subject_root':sr,'cases_sha256':sha((d/'cases.json').read_bytes()),'donor_sha256':sha((d/'donor.json').read_bytes()),'summary':s};cr=f.root('MCCT.T6R1.CORRESPONDENCE.V1',corr);occ={'correspondence_root':cr,'environment':load(d/'environment.json'),'artifacts':{p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file()}}
    save(d/'identity.json',{'subject':sub,'subject_root':sr,'correspondence':corr,'correspondence_root':cr,'occurrence':occ,'occurrence_root':f.root('MCCT.T6R1.OCCURRENCE.V1',occ)});base.seal(d);return s

def verify(d,supp):
    d=Path(d);count=base.check_manifest(d);im,src=m.make();need(load(d/'image.json')==im,'IMAGE');dr=donor(supp);need(load(d/'donor.json')==dr,'DONOR_REPLAY');need((d/'direct/entry.elf').read_bytes()==direct.build(im)[0],'DIRECT_REBUILD');need((d/'native/entry.elf').read_bytes()==boot.ref.build(im)[0],'NATIVE_REBUILD')
    for n in ('gcc','clang'):
        for name,text in native.emit(im).items():need((d/n/name).read_bytes()==text.encode('ascii'),'C_SOURCE_REBUILD')
    rec=load(d/'native/construction.json');oo,fr,ln,req,elf,_=boot.expected_compile(m.sources(),m.CONFIG,im)
    need(rec['source_to_link']=={'objects':[blob(x) for x in oo],'frame':blob(fr),'linked':blob(ln)} and rec['x64_request']==blob(req) and rec['x64_elf']==blob(elf),'SOURCE_LINK_X64_REPLAY')
    for t in TARGETS:
        td=d/'native'/t;req=lower.expected_request(m.sources(),m.CONFIG,t);a=(td/'actions.bin').read_bytes();p=(td/'plan.bin').read_bytes();e=(td/'entry.elf').read_bytes();need((td/'request.bin').read_bytes()==req and actions.reference(a)==m.computed(p) and plan.reference(p)==m.computed(e),'PORTABLE_REPLAY');need(rec['portable'][t]=={n:blob(b) for n,b in [('request',req),('actions',a),('plan',p),('elf',e)]},'PORTABLE_BINDING')
    rows=load(d/'cases.json');cases=list(m.roster());need(len(rows)==len(cases),'ROSTER');sys.setrecursionlimit(10000)
    # Replay interpreter and byte models, never launch archived executables or shared libraries.
    with tempfile.TemporaryDirectory(prefix='mcct-t6r1-model-') as tmp:
        lib=Path(tmp)/'model.so';fast_model.build(lib,'gcc');eng=fast_model.Engine(lib);models={t:eng.process(t,(d/'native'/t/'entry.elf').read_bytes()) for t in TARGETS}
        for c,r in zip(cases,rows):
            exp=c['expected'];need(m.reference(c['raw'])==exp and r['id']==c['id'] and r['kind']==c['kind'] and r['input']==blob(c['raw']) and r['expected']==exp and r['match'] is True and r['native']=={n:exp for n in LANES},'CASE:'+c['id'])
            it={'source':oracle.execute(src,c['raw']),'ir':ir.evaluate(im,c['raw'])} if c['interpret'] else {};mo={t:models[t].run(c['raw'],'rec_ru',max_steps=100_000_000,chunk=4096) for t in TARGETS} if c['interpret'] else {};need(r['interpret']==it and r['models']==mo and all(v==exp for v in [*it.values(),*(x['outcome'] for x in mo.values())]),'MODELED_REPLAY')
            if c['id'] in dr['records']:
                rd=dr['records'][c['id']];raws=[m.decode_vm(braw(exp))] if c['kind']=='vm' else [m.decode_co(c['raw'],braw(exp))[n] for n in ('baseline','candidate')];v=[{'status':'PASS','result_i64':x[1],'steps':x[2],'program_sha256':sha(bytes.fromhex(p['projection_hex']))} if not x[0] else {'status':'REFUSED','reason':STATUS[x[0]]} for p,x in zip(rd['vm'],raws)];expected={'vm':v};
                if 'rsc' in rd:expected['rsc']=rd['rsc']['expected']
                need(r['legacy']==expected,'LEGACY_RECORD_REPLAY')
            else:need('legacy' not in r,'LEGACY_ROSTER')
    s=summary(rows,dr);need(s==load(d/'summary.json'),'SUMMARY');i=load(d/'identity.json');sub=subject(im,dr,rows);sr=f.root('MCCT.T6R1.SUBJECT.V1',sub);corr={'subject_root':sr,'cases_sha256':sha((d/'cases.json').read_bytes()),'donor_sha256':sha((d/'donor.json').read_bytes()),'summary':s};cr=f.root('MCCT.T6R1.CORRESPONDENCE.V1',corr);need(i['subject']==sub and i['subject_root']==sr and i['correspondence']==corr and i['correspondence_root']==cr,'IDENTITY');occ=i['occurrence'];need(occ['correspondence_root']==cr and occ['environment']==load(d/'environment.json') and i['occurrence_root']==f.root('MCCT.T6R1.OCCURRENCE.V1',occ),'OCCURRENCE');need(all(sha((d/n).read_bytes())==h for n,h in occ['artifacts'].items()),'OCCURRENCE_ARTIFACTS')
    return {'status':'PASS','manifest_entries':count,'cases':len(rows),'modeled_replays':s['portable_model_observations'],'archived_execution':False,**STANDING}
