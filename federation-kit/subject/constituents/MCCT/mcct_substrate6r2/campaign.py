"""Fresh bounded native and pinned donor qualification. No archived binaries run."""
import hashlib,json,os,platform,sys,subprocess,tempfile,zipfile
from pathlib import Path,PurePosixPath
from . import model as m
from mcct_boot4 import campaign as base
from mcct_boot4r3 import model as obj
from mcct_boot4r4 import model as bm,campaign as boot
from mcct_general2 import native,reference as ir,source_oracle as oracle,frontend as f
from mcct_general3 import direct
from mcct_general4 import knowledge as k
from mcct_portable7 import campaign as p7,actions
from mcct_portable8 import campaign as p8,lower
from mcct_portable6 import plan
from mcct_portable9 import fast_model
from mcct_substrate6 import campaign as prev
from mosaic_mcct.substrate2.api import source as arena_source,decode_graph,decode_rsc
from mosaic_mcct.selfhost.campaign import native_run
ROOT=m.ROOT;need=m.need;save=base.save;load=base.load;sha=base.sha;blob=prev.blob
PIN='79f6e6f856f72be48cdf1cfcc781fb8bb47e717151c9b7897cc7101398d71ebf'
LANES=('direct','gcc','clang','reconstructed');TARGETS=('aarch64','riscv64')
BOUND={**m.vm.BOUND,'cgre_external_effects':False,'admission':'NOT_ESTABLISHED'}

def donor(supp,cgre):
 supp,cgre=Path(supp),Path(cgre);need(sha(supp.read_bytes())==k.j.PIN,'UCM_PIN');need(sha(cgre.read_bytes())==PIN,'CGRE_PIN')
 with tempfile.TemporaryDirectory(prefix='mcct-t6r2-') as tmp:
  d=Path(tmp);src=d/'ucm';src.mkdir();cg=d/'cgre';cg.mkdir();prefix='supplementary-r001/ucm-r049-kit/'
  with zipfile.ZipFile(supp) as z:
   manifest=z.read(prefix+'KIT-MANIFEST.json');need(sha(manifest)==k.KIT_PIN,'UCM_KIT_PIN');rows=json.loads(manifest)['members'];paths=k.extract_prefix(z,prefix+'src/',src);expected={r['path'][4:]:(r['sha256'],r['bytes']) for r in rows if r['path'].startswith('src/')};need(paths==set(expected) and all((sha((src/n).read_bytes()),(src/n).stat().st_size)==v for n,v in expected.items()),'UCM_SOURCE_INVENTORY')
  with zipfile.ZipFile(cgre) as z:
   members=z.infolist();need(all(not a.is_dir() and a.filename.startswith('mosaic-cgre/') and '..' not in PurePosixPath(a.filename).parts and '\\' not in a.filename for a in members),'CGRE_MEMBERS')
   for a in members:
    q=cg/a.filename.removeprefix('mosaic-cgre/');need(not q.exists(),'CGRE_DUPLICATE');q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(z.read(a))
  n=base.check_manifest(cg);env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C','PYTHONPATH':os.pathsep.join([str(src),str(cg/'src'),str(ROOT)])};p=subprocess.run([sys.executable,'-B','-m','mcct_substrate6r2.donor'],cwd=d,capture_output=True,env=env,timeout=180);need(p.returncode==0,'DONOR_FAILURE:'+p.stderr.decode(errors='replace')[-3000:]);return {'ucm_archive_sha256':k.j.PIN,'ucm_kit_manifest_sha256':k.KIT_PIN,'ucm_source_files':len(paths),'cgre_archive_sha256':PIN,'cgre_source_files':n,'cgre_runtime_sha256':sha((cg/'src/mosaic_cgre/runtime.py').read_bytes()),'ucm_native_core_sha256':sha((src/'ucm/native_core.py').read_bytes()),'records':json.loads(p.stdout)}

def build_native(d,im):
 d.mkdir();ps=p7.compile_native(d/'bootstrap');g=d/'bootstrap/generation';p=p8.build_lowerer(d,g);linked,obs=p8.frame_native(g,m.sources(),m.CONFIG,{})
 req=bm.request(linked,m.CONFIG);v=direct.run(g/'backend.elf',req,'rec_ru');need(v['status']=='COMPUTED','X64_BACKEND:'+str(v)[:200]);elf=bytes.fromhex(v['output_hex']);need(elf==boot.ref.build(im)[0],'X64_BACKEND_REFERENCE');entry=boot.binary(d/'entry.elf',elf)
 rec={'source_to_link':obs,'request':blob(req),'elf':blob(elf),'portable':{}}
 for t in TARGETS:
  request=lower.request(linked,m.CONFIG,t);v=direct.run(p,request,'rec_ru');need(v['status']=='COMPUTED','PORTABLE_LOWER:'+str(v)[:200]);act=bytes.fromhex(v['output_hex']);v=direct.run(ps['encoder'],act,'rec_ru');need(v['status']=='COMPUTED','PORTABLE_ENCODER:'+str(v)[:200]);pl=bytes.fromhex(v['output_hex']);need(actions.reference(act)==m.vm.computed(pl),'ENCODER_REFERENCE');v=direct.run(ps['finalizer'],pl,'rec_ru');need(v['status']=='COMPUTED','PORTABLE_FINALIZER:'+str(v)[:200]);binary=bytes.fromhex(v['output_hex']);need(plan.reference(pl)==m.vm.computed(binary),'FINALIZER_REFERENCE');td=d/t;td.mkdir();(td/'request.bin').write_bytes(request);(td/'actions.bin').write_bytes(act);(td/'plan.bin').write_bytes(pl);boot.binary(td/'entry.elf',binary);rec['portable'][t]={n:blob(b) for n,b in [('request',request),('actions',act),('plan',pl),('elf',binary)]}
 save(d/'construction.json',rec);return entry

def legacy(d):
 paths=prev.legacy_build(d);compiler=d/'compiler.elf'
 for n in ('ucl_lower','graph'):
  rc,b=native_run(compiler,arena_source(n));need(rc==0,'LEGACY_BUILD_'+n);paths[n]=boot.binary(d/(n+'.elf'),b)
 return paths

def legacy_compare(rec,paths):
 r={'projections':[]}
 for p in rec['programs']:
  rc,b=native_run(paths['ucl_lower'],bytes.fromhex(p['wire_hex']));need(rc==0 and b.hex()==p['projection_hex'],'LEGACY_PROJECTION');r['projections'].append(blob(b))
 if 'graph' in rec:
  a=rec['graph'];rc,b=native_run(paths['graph'],bytes.fromhex(a['wire_hex']));need(rc==0,'LEGACY_GRAPH');x=decode_graph(b,a['binding']);need(x==a['expected'],'LEGACY_GRAPH_CORRESPONDENCE');r['graph']=x
  a=rec['rsc'];rc,b=native_run(paths['rsc'],bytes.fromhex(a['wire_hex']));need(rc==0,'LEGACY_RSC');x=decode_rsc(b,a['contract'],a['rows']);need(x==a['expected'],'LEGACY_RSC_CORRESPONDENCE');r['rsc']=x
 return r

def desc(v):
 if v['status']=='COMPUTED':return {'status':'COMPUTED',**blob(bytes.fromhex(v['output_hex']))}
 return v

def summary(rows,dr):
 co=[m.unpack_output(bytes.fromhex(r['expected']['output_hex']))['choice'] for r in rows if r['kind']=='chain'];return {'schema':'mcct.maturity6r2.summary.v1','status':'PASS_BOUNDED' if all(r['match'] for r in rows) else 'HELD_WITNESS_DISAGREEMENT','cases':len(rows),'matched':sum(r['match'] for r in rows),'source_vm_cases':sum(r['kind']=='vm' for r in rows),'matched_chain_cases':len(co),'ordinary_controls':sum(r['kind']=='control' for r in rows),'native_observations':sum(len(r['native']) for r in rows),'interpreter_observations':sum(len(r['interpreters']) for r in rows),'modeled_observations':sum(len(r['models']) for r in rows),'donor_source_and_projection_checks':sum(len(r['programs']) for r in dr['records'].values()),'legacy_projection_checks':sum(len(r.get('legacy',{}).get('projections',[])) for r in rows),'donor_cgre_occurrences':sum('graph' in r for r in dr['records'].values()),'legacy_graph_checks':sum('graph' in r.get('legacy',{}) for r in rows),'donor_rsc_checks':sum('rsc' in r for r in dr['records'].values()),'candidate_selected':co.count(2),'baseline_retained':co.count(1),'no_selection':co.count(0),'target_native_executions':0,'ugk_occurrences':0,**BOUND}

def qualify(d,supp,cgre,authorized):
 need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','HOST');d=prev.external(d);d.mkdir(parents=True,exist_ok=False);sys.setrecursionlimit(10000);save(d/'environment.json',base.metadata());im,src=m.make();save(d/'image.json',im);dr=donor(supp,cgre);save(d/'donor.json',dr);print('pinned donor records',len(dr['records']),flush=True)
 paths={'direct':direct.write(im,d/'direct'),'gcc':native.build(im,d/'gcc','gcc'),'clang':native.build(im,d/'clang','clang'),'reconstructed':build_native(d/'native',im)};lp=legacy(d/'legacy');print('fresh native and legacy builds ready',flush=True)
 lib=d/'model.so';save(d/'model-build.json',fast_model.build(lib,'gcc'));eng=fast_model.Engine(lib);models={t:eng.process(t,(d/'native'/t/'entry.elf').read_bytes()) for t in TARGETS};rows=[]
 for c in m.roster():
  raw=c['raw'];exp=m.reference(raw);need(exp['status']==('REFUSED' if c['kind']=='control' else 'COMPUTED'),'ROSTER_REFERENCE:'+c['id']);obs={n:native.run(paths[n],raw) if n in ('gcc','clang') else direct.run(paths[n],raw,'rec_ru') for n in LANES};it={'source':oracle.execute(src,raw),'ir':ir.evaluate(im,raw)} if c['interpret'] else {};mo={t:models[t].run(raw,'rec_ru',max_steps=100_000_000,chunk=4096) for t in TARGETS} if c['interpret'] else {};match=all(v==exp for v in [*obs.values(),*it.values(),*(r['outcome'] for r in mo.values())]);row={'id':c['id'],'kind':c['kind'],'input':blob(raw),'expected':exp,'native':{n:desc(v) for n,v in obs.items()},'interpreters':{n:desc(v) for n,v in it.items()},'models':{t:{**v,'outcome':desc(v['outcome'])} for t,v in mo.items()},'match':match}
  if not match:
   save(d/'cases.json',rows);save(d/'hold.json',{'id':c['id'],'raw_hex':raw.hex(),'expected':exp,'native':obs,'interpreters':it,'models':mo});base.seal(d);raise ValueError('WITNESS_DISAGREEMENT:'+c['id'])
  if c['id'] in dr['records']:row['legacy']=legacy_compare(dr['records'][c['id']],lp)
  rows.append(row)
  if len(rows)%100==0 or c['kind']!='vm':print(len(rows),c['id'],'PASS',flush=True)
 save(d/'cases.json',rows);s=summary(rows,dr);save(d/'summary.json',s);sub={'source_manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'image_root':im['image_root'],'donor':{k:v for k,v in dr.items() if k!='records'},'roster':[{'id':r['id'],'input':r['input'],'expected':desc(r['expected'])} for r in rows],**BOUND};sr=f.root('MCCT.T6R2.SUBJECT.V1',sub);cor={'subject_root':sr,'cases':blob((d/'cases.json').read_bytes()),'donor':blob((d/'donor.json').read_bytes()),'summary':s};cr=f.root('MCCT.T6R2.CORRESPONDENCE.V1',cor);occ={'correspondence_root':cr,'environment':load(d/'environment.json'),'artifacts':{p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file()}};save(d/'identity.json',{'subject':sub,'subject_root':sr,'correspondence':cor,'correspondence_root':cr,'occurrence':occ,'occurrence_root':f.root('MCCT.T6R2.OCCURRENCE.V1',occ)});base.seal(d);return s

def verify(d,supp,cgre):
 d=Path(d);count=base.check_manifest(d);sys.setrecursionlimit(10000);im,src=m.make();need(im==load(d/'image.json'),'IMAGE');dr=donor(supp,cgre);need(dr==load(d/'donor.json'),'DONOR_REPLAY');rows=load(d/'cases.json');cs=list(m.roster());need(len(cs)==len(rows),'ROSTER_COUNT')
 # Fresh hosted reference generates the native x64 executable; models decode guest bytes, never run archived binaries.
 need((d/'direct/entry.elf').read_bytes()==direct.build(im)[0],'DIRECT_REGEN');need((d/'native/entry.elf').read_bytes()==boot.ref.build(im)[0],'RECONSTRUCTED_REGEN')
 with tempfile.TemporaryDirectory(prefix='mcct-t6r2-verify-') as tmp:
  lib=Path(tmp)/'model.so';fast_model.build(lib,'gcc');eng=fast_model.Engine(lib);models={}
  for t in TARGETS:
   td=d/'native'/t;req=(td/'request.bin').read_bytes();need(req==lower.expected_request(m.sources(),m.CONFIG,t),'PORTABLE_REQUEST');act=(td/'actions.bin').read_bytes();pl=(td/'plan.bin').read_bytes();b=(td/'entry.elf').read_bytes();need(actions.reference(act)==m.vm.computed(pl) and plan.reference(pl)==m.vm.computed(b),'PORTABLE_CHAIN');models[t]=eng.process(t,b)
  for c,r in zip(cs,rows):
   raw=c['raw'];exp=m.reference(raw);need(r['id']==c['id'] and r['kind']==c['kind'] and r['input']==blob(raw) and r['expected']==exp and r['match'] and set(r['native'])==set(LANES) and all(v==desc(exp) for v in r['native'].values()),'CASE:'+c['id']);need(set(r['interpreters'])==({'source','ir'} if c['interpret'] else set()) and set(r['models'])==(set(TARGETS) if c['interpret'] else set()),'WITNESS_ROSTER')
   if c['interpret']:
    need(r['interpreters']=={'source':desc(oracle.execute(src,raw)),'ir':desc(ir.evaluate(im,raw))} and all(v==desc(exp) for v in r['interpreters'].values()),'INTERPRETER_REPLAY')
    for t,p in models.items():
     v=p.run(raw,'rec_ru',max_steps=100_000_000,chunk=4096);need(v['outcome']==exp and {**v,'outcome':desc(v['outcome'])}==r['models'][t],'MODEL_REPLAY')
   if c['id'] in dr['records']:
    a=dr['records'][c['id']];want={'projections':[blob(bytes.fromhex(v['projection_hex'])) for v in a['programs']]};
    if 'graph' in a:want.update(graph=a['graph']['expected'],rsc=a['rsc']['expected'])
    need(r['legacy']==want,'LEGACY_RECORD')
   else:need('legacy' not in r,'UNEXPECTED_LEGACY')
 need(summary(rows,dr)==load(d/'summary.json'),'SUMMARY');ids=load(d/'identity.json');need(ids['subject']['source_manifest']==blob((ROOT/'SHA256SUMS').read_bytes()) and ids['subject']['roster']==[{'id':r['id'],'input':r['input'],'expected':desc(r['expected'])} for r in rows] and ids['subject_root']==f.root('MCCT.T6R2.SUBJECT.V1',ids['subject']),'SUBJECT');need(ids['correspondence']['subject_root']==ids['subject_root'] and ids['correspondence']['cases']==blob((d/'cases.json').read_bytes()) and ids['correspondence']['donor']==blob((d/'donor.json').read_bytes()) and ids['correspondence_root']==f.root('MCCT.T6R2.CORRESPONDENCE.V1',ids['correspondence']),'CORRESPONDENCE');need(ids['occurrence']['correspondence_root']==ids['correspondence_root'] and ids['occurrence_root']==f.root('MCCT.T6R2.OCCURRENCE.V1',ids['occurrence']) and all(sha((d/n).read_bytes())==h for n,h in ids['occurrence']['artifacts'].items()),'OCCURRENCE');return {'status':'PASS','evidence_files':count,'cases':len(rows),'donor_records':len(dr['records']),'archived_binaries_executed':0,**BOUND}
