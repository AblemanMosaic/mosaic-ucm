"""Fresh pinned-source witnesses, native reconstruction and passive replay."""
import json,os,platform,subprocess,sys,tempfile,zipfile
from pathlib import Path
from . import model as m
from mcct_boot4 import campaign as base
from mcct_boot4r4 import model as bm,campaign as boot
from mcct_general2 import native,reference as ir,source_oracle as oracle,frontend as f
from mcct_general3 import direct
from mcct_general4 import knowledge as k
from mcct_portable7 import campaign as p7,actions
from mcct_portable8 import campaign as p8,lower
from mcct_portable6 import plan
from mcct_portable9 import fast_model
from mcct_substrate6 import campaign as prev
ROOT=m.ROOT;need=m.need;save=base.save;load=base.load;sha=base.sha;blob=prev.blob
LANES=tuple(m.MAGIC);WITNESSES=('direct','gcc','clang','reconstructed');TARGETS=('aarch64','riscv64')
BOUND={**m.BOUND,'independent_acceptance':'HELD','admission':'NOT_ESTABLISHED','obligations_discharged':0,'adversarial_campaign':False}

def donor(supp,request=None):
    supp=Path(supp);need(sha(supp.read_bytes())==k.j.PIN,'SUPPLEMENTARY_PIN');prefix='supplementary-r001/ucm-r049-kit/'
    with tempfile.TemporaryDirectory(prefix='mcct-t6r3-donor-') as tmp:
        d=Path(tmp);src=d/'src';src.mkdir()
        with zipfile.ZipFile(supp) as z:
            manifest=z.read(prefix+'KIT-MANIFEST.json');need(sha(manifest)==k.KIT_PIN,'KIT_PIN');rows=json.loads(manifest)['members'];paths=k.extract_prefix(z,prefix+'src/',src)
            expected={x['path'][4:]:(x['sha256'],x['bytes']) for x in rows if x['path'].startswith('src/')};need(paths==set(expected) and all((sha((src/n).read_bytes()),(src/n).stat().st_size)==v for n,v in expected.items()),'DONOR_SOURCE_INVENTORY')
        env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C','PYTHONPATH':str(src)+os.pathsep+str(ROOT)}
        cmd=[sys.executable,'-B','-m','mcct_substrate6r3.donor']+(['--pack'] if request is not None else [])
        p=subprocess.run(cmd,input=m.canonical(request) if request is not None else None,cwd=d,capture_output=True,env=env,timeout=180)
        need(p.returncode==0,'DONOR_FAILURE:'+p.stderr.decode(errors='replace')[-3000:]);return {'archive_sha256':k.j.PIN,'kit_manifest_sha256':k.KIT_PIN,'verified_source_files':len(paths),'source_pins':{n:sha((src/n).read_bytes()) for n in ('ucm/realization.py','ucm/amcas.py','uclsh/compiler.py','uclsh/diverse_seed.py','uclsh/vm.py','uclsh/kernel.py','uclop/canonical.py')},'records':json.loads(p.stdout)}

def raw(v):need(v['status']=='COMPUTED','COMPUTATION_REQUIRED');return bytes.fromhex(v['output_hex'])
def desc(v):return {'status':'COMPUTED',**blob(raw(v))} if v['status']=='COMPUTED' else v

def build_native(d,images):
    d.mkdir();ps=p7.compile_native(d/'bootstrap');g=d/'bootstrap/generation';p=p8.build_lowerer(d,g);paths={};rec={};cache={}
    for lane,im in images.items():
        ld=d/lane;ld.mkdir();ss=m.sources(lane);cfg=m.config(lane);linked,obs=p8.frame_native(g,ss,cfg,cache);req=bm.request(linked,cfg);elf=raw(direct.run(g/'backend.elf',req,'rec_ru'));need(elf==boot.ref.build(im)[0],'X64_BACKEND:'+lane);paths[lane]=boot.binary(ld/'entry.elf',elf);r={'source_to_link':obs,'request':blob(req),'elf':blob(elf),'portable':{}}
        for t in TARGETS:
            request=lower.request(linked,cfg,t);need(request==lower.expected_request(ss,cfg,t),'REQUEST_REFERENCE');act=raw(direct.run(p,request,'rec_ru'));pl=raw(direct.run(ps['encoder'],act,'rec_ru'));need(actions.reference(act)==m.computed(pl),'ENCODER_REFERENCE');binary=raw(direct.run(ps['finalizer'],pl,'rec_ru'));need(plan.reference(pl)==m.computed(binary),'FINALIZER_REFERENCE');td=ld/t;td.mkdir();
            for name,value in [('request',request),('actions',act),('plan',pl)]: (td/(name+'.bin')).write_bytes(value)
            boot.binary(td/'entry.elf',binary);r['portable'][t]={name:blob(value) for name,value in [('request',request),('actions',act),('plan',pl),('elf',binary)]}
        rec[lane]=r
    save(d/'construction.json',rec);return paths

def compositions(cases,actual):
    byid={c['id']:c for c in cases};out={}
    for c in cases:
        if 'composition_case' not in c:continue
        pair=byid[c['composition_case']];r=m.decode_constraint(actual[pair['id']],pair['contract']);projection=m.project_tessera(pair['contract'],r['hard_ids']);need(projection==pair['donor']['projection'],'PROJECTED_TESSERA');obligations=json.loads(actual[c['id']]);compiled=m.assemble_ir(c['contract'],obligations,projection);need(compiled==c['donor'],'AMCAS_COMPOSITION');out[c['id']]={'constraint_case':pair['id'],'contract_root':c['contract']['contract_root'],'obligation_rows':len(obligations),'projection_root':projection['root'],'ir_root':compiled['ir_root'],'compiled':compiled}
    return out

def summary(rows,dr,comps):
    cs=dr['records']['cases'];valid=[c for c in cs if 'contract' in c];cr=[c for c in valid if c['lane']=='constraint'];ob=[c for c in valid if c['lane']=='obligation']
    return {'schema':'mcct.maturity6r3.summary.v1','status':'PASS_BOUNDED' if all(r['match'] for r in rows) else 'HELD_WITNESS_DISAGREEMENT','cases':len(rows),'matched':sum(r['match'] for r in rows),'constraint_cases':len(cr),'obligation_cases':len(ob),'ordinary_wire_controls':len(cs)-len(valid),'native_observations':sum(len(r['native']) for r in rows),'interpreter_observations':sum(len(r['interpreters']) for r in rows),'portable_model_observations':sum(len(r['models']) for r in rows),'uclsh_compiler_correspondences':len(dr['records']['ucl_modules']),'uclsh_vm_calls':2*len(cr),'constraint_predicate_observations_per_donor':sum(len(c['contract']['constraints'])*2 for c in cr),'after_admissible':sum(c['decoded']['after_admissible'] for c in cr),'preserved':sum(c['decoded']['preserved'] for c in cr),'frozen_axis_violation_cases':sum(bool(c['decoded']['frozen_axis_violations']) for c in cr),'compiled_amcas_obligations':sum(len(c['donor']['obligations']) for c in ob),'complete_ir_compositions':len(comps),'target_native_executions':0,'donor_source_files':dr['verified_source_files'],**BOUND}

def qualify(d,supp,authorized):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');d=prev.external(d);d.mkdir(parents=True,exist_ok=False);sys.setrecursionlimit(10000);save(d/'environment.json',base.metadata());dr=donor(supp);save(d/'donor.json',dr);cs=dr['records']['cases'];print('pinned donor cases',len(cs),flush=True)
    images={};sources={};paths={}
    for lane in LANES:
        images[lane],sources[lane]=m.make(lane);ld=d/lane;ld.mkdir();save(ld/'image.json',images[lane]);paths[lane]={'direct':direct.write(images[lane],ld/'direct'),'gcc':native.build(images[lane],ld/'gcc','gcc'),'clang':native.build(images[lane],ld/'clang','clang')}
    rebuilt=build_native(d/'native',images);lib=d/'model.so';save(d/'model-build.json',fast_model.build(lib,'gcc'));eng=fast_model.Engine(lib);models={(lane,t):eng.process(t,(d/'native'/lane/t/'entry.elf').read_bytes()) for lane in LANES for t in TARGETS};print('fresh native builds ready',flush=True)
    for lane in LANES:paths[lane]['reconstructed']=rebuilt[lane]
    rows=[];actual={}
    for c in cs:
        lane=c['lane'];data=bytes.fromhex(c['raw_hex']);exp=c['expected'];need(m.reference(lane,data)==exp,'REFERENCE:'+c['id']);obs={n:(native.run(p,data) if n in ('gcc','clang') else direct.run(p,data,'rec_ru')) for n,p in paths[lane].items()};it={};mo={}
        # Full-size AMCAS rows exercise the actual native paths. Interpreters and
        # portable models have an explicitly smaller roster for bounded wall time.
        if c['interpret'] and c['id'] not in ('obligation/parent','obligation/conditional-effect'):
            it={'source':oracle.execute(sources[lane],data),'ir':ir.evaluate(images[lane],data)};mo={t:models[lane,t].run(data,'rec_ru',max_steps=100_000_000,chunk=4096) for t in TARGETS}
        match=all(x==exp for x in [*obs.values(),*it.values(),*(v['outcome'] for v in mo.values())]);row={'id':c['id'],'lane':lane,'input':blob(data),'expected':desc(exp),'native':{n:desc(x) for n,x in obs.items()},'interpreters':{n:desc(x) for n,x in it.items()},'models':{n:{**x,'outcome':desc(x['outcome'])} for n,x in mo.items()},'match':match};rows.append(row)
        if not match:save(d/'cases.json',rows);save(d/'hold.json',{'case':c,'native':obs,'interpreters':it,'models':mo});base.seal(d);raise ValueError('WITNESS_DISAGREEMENT:'+c['id'])
        if exp['status']=='COMPUTED':
            b=raw(obs['reconstructed']);actual[c['id']]=b
            if lane=='constraint':
                decoded=m.decode_constraint(b,c['contract']);need(decoded==c['decoded'] and m.project_tessera(c['contract'],decoded['hard_ids'])==c['donor']['projection'],'DONOR_CONSTRAINT:'+c['id'])
            else:need(json.loads(b)==c['donor']['obligations'],'DONOR_OBLIGATIONS:'+c['id'])
        if len(rows)%25==0 or lane=='obligation':print(len(rows),c['id'],'PASS',flush=True)
    comps=compositions(cs,actual);save(d/'compositions.json',comps);save(d/'cases.json',rows);s=summary(rows,dr,comps);save(d/'summary.json',s)
    subject={'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'donor':{n:v for n,v in dr.items() if n!='records'},'images':{n:i['image_root'] for n,i in images.items()},'roster':[{'id':r['id'],'input':r['input'],'expected':r['expected']} for r in rows],**BOUND};sr=f.root('MCCT.T6R3.SUBJECT.V1',subject);cor={'subject_root':sr,'cases':blob((d/'cases.json').read_bytes()),'donor':blob((d/'donor.json').read_bytes()),'composition':blob((d/'compositions.json').read_bytes()),'summary':s};cr=f.root('MCCT.T6R3.CORRESPONDENCE.V1',cor);occ={'correspondence_root':cr,'environment':load(d/'environment.json'),'artifacts':{p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file()}};save(d/'identity.json',{'subject':subject,'subject_root':sr,'correspondence':cor,'correspondence_root':cr,'occurrence':occ,'occurrence_root':f.root('MCCT.T6R3.OCCURRENCE.V1',occ)});base.seal(d);return s

def verify(d,supp):
    d=Path(d);count=base.check_manifest(d);sys.setrecursionlimit(10000);dr=donor(supp);need(dr==load(d/'donor.json'),'DONOR_REPLAY');cs=dr['records']['cases'];rows=load(d/'cases.json');need(len(cs)==len(rows),'ROSTER_COUNT');images={};sources={};actual={}
    with tempfile.TemporaryDirectory(prefix='mcct-t6r3-verify-') as tmp:
        lib=Path(tmp)/'model.so';fast_model.build(lib,'gcc');eng=fast_model.Engine(lib);models={}
        for lane in LANES:
            im,src=m.make(lane);images[lane]=im;sources[lane]=src;ld=d/lane;need(load(ld/'image.json')==im,'IMAGE');need((ld/'direct/entry.elf').read_bytes()==direct.build(im)[0] and (d/'native'/lane/'entry.elf').read_bytes()==boot.ref.build(im)[0],'ELF_REGEN')
            for cc in ('gcc','clang'):
                for name,text in native.emit(im).items():need((ld/cc/name).read_bytes()==text.encode('ascii'),'C_REGEN')
            for t in TARGETS:
                td=d/'native'/lane/t;req=(td/'request.bin').read_bytes();act=(td/'actions.bin').read_bytes();pl=(td/'plan.bin').read_bytes();elf=(td/'entry.elf').read_bytes();need(req==lower.expected_request(m.sources(lane),m.config(lane),t),'PORTABLE_REQUEST');need(actions.reference(act)==m.computed(pl) and plan.reference(pl)==m.computed(elf),'PORTABLE_CHAIN');models[lane,t]=eng.process(t,elf)
        for c,r in zip(cs,rows):
            lane=c['lane'];data=bytes.fromhex(c['raw_hex']);exp=m.reference(lane,data);need(exp==c['expected'] and r['id']==c['id'] and r['lane']==lane and r['input']==blob(data) and r['expected']==desc(exp) and r['match'] and set(r['native'])==set(WITNESSES) and all(x==desc(exp) for x in r['native'].values()),'CASE:'+c['id']);active=c['interpret'] and c['id'] not in ('obligation/parent','obligation/conditional-effect');need(set(r['interpreters'])==({'source','ir'} if active else set()) and set(r['models'])==(set(TARGETS) if active else set()),'WITNESS_ROSTER')
            if active:
                need(r['interpreters']=={'source':desc(oracle.execute(sources[lane],data)),'ir':desc(ir.evaluate(images[lane],data))} and all(x==desc(exp) for x in r['interpreters'].values()),'INTERPRETER_REPLAY')
                for t in TARGETS:
                    v=models[lane,t].run(data,'rec_ru',max_steps=100_000_000,chunk=4096);need(v['outcome']==exp and {**v,'outcome':desc(v['outcome'])}==r['models'][t],'MODEL_REPLAY')
            if exp['status']=='COMPUTED':actual[c['id']]=raw(exp)
    comps=compositions(cs,actual);need(comps==load(d/'compositions.json'),'COMPOSITION_REPLAY');need(summary(rows,dr,comps)==load(d/'summary.json'),'SUMMARY');ids=load(d/'identity.json');s=ids['subject'];c=ids['correspondence'];o=ids['occurrence'];need(s['source_manifest']==blob((ROOT/'SHA256SUMS').read_bytes()) and s['images']=={n:i['image_root'] for n,i in images.items()} and s['donor']=={n:v for n,v in dr.items() if n!='records'} and s['roster']==[{'id':r['id'],'input':r['input'],'expected':r['expected']} for r in rows] and ids['subject_root']==f.root('MCCT.T6R3.SUBJECT.V1',s),'SUBJECT');need(c['subject_root']==ids['subject_root'] and c['cases']==blob((d/'cases.json').read_bytes()) and c['donor']==blob((d/'donor.json').read_bytes()) and c['composition']==blob((d/'compositions.json').read_bytes()) and c['summary']==load(d/'summary.json') and ids['correspondence_root']==f.root('MCCT.T6R3.CORRESPONDENCE.V1',c),'CORRESPONDENCE');need(o['correspondence_root']==ids['correspondence_root'] and ids['occurrence_root']==f.root('MCCT.T6R3.OCCURRENCE.V1',o) and all(sha((d/n).read_bytes())==h for n,h in o['artifacts'].items()),'OCCURRENCE');return {'status':'PASS','evidence_files':count,'cases':len(rows),'compiled_ir':len(comps),'archived_binaries_executed':0,**BOUND}
