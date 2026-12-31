"""Fresh source-bound native integration with separately loaded UGK fixture authority."""
import json,os,platform,subprocess,sys,tempfile,shutil,zipfile
from pathlib import Path
from . import model as m
from mcct_boot4 import campaign as base
from mcct_boot4r4 import campaign as boot,model as bm
from mcct_general3 import direct
from mcct_portable7 import campaign as p7
from mcct_portable8 import campaign as p8
from mcct_substrate6r3 import campaign as r3
from mcct_substrate6 import campaign as prev
from mosaic_mcct.dependencies import bind
ROOT=m.ROOT;need=m.need;save=base.save;load=base.load

def build(d):
    d.mkdir();seed=p7.compile_native(d/'bootstrap');g=d/'bootstrap/generation';cache={};images={};construction={}
    for lane in m.LANES:
        ld=d/lane;ld.mkdir();im,_=m.make(lane);save(ld/'image.json',im);a=direct.build(im)[0];linked,obs=p8.frame_native(g,m.sources(lane),m.config(lane),cache);request=bm.request(linked,m.config(lane));b=r3.raw(direct.run(g/'backend.elf',request,'rec_ru'));need(b==boot.ref.build(im)[0],'RECONSTRUCTED_ELF_REFERENCE');boot.binary(ld/'direct.elf',a);boot.binary(ld/'reconstructed.elf',b);images[lane]={'direct':m.blob(a),'reconstructed':m.blob(b)};construction[lane]={'source_to_link':obs,'backend_request':m.blob(request),'image_root':im['image_root'],'images':images[lane]}
    save(d/'construction.json',construction);return images

def worker(donor,state,op,path):
    # Exact donor in a fresh process, isolated public fixture genesis. No existing deployment discovery.
    env={**os.environ,'UGK_GENESIS_DIR':str(state.resolve()),'UGK_STATE_DIR':str(state.resolve()),'ACIS_STATE_DIR':str(state.resolve()),'PYTHONPATH':os.pathsep.join((str(donor.resolve()),str(ROOT))),'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C'}
    p=subprocess.run([sys.executable,'-B','-m','mcct_substrate6r4.fixture',op,str(path.resolve())],cwd=state.parent,env=env,capture_output=True,text=True,timeout=180)
    return p

def verify_worker(donor,state,d):
    env={**os.environ,'UGK_GENESIS_DIR':str(state.resolve()),'UGK_STATE_DIR':str(state.resolve()),'ACIS_STATE_DIR':str(state.resolve()),'PYTHONPATH':os.pathsep.join((str(donor.resolve()),str(ROOT))),'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C'}
    p=subprocess.run([sys.executable,'-B','-m','mcct_substrate6r4.replay',str(d.resolve())],cwd=state.parent,env=env,capture_output=True,text=True,timeout=180)
    need(p.returncode==0,'UGK_REPLAY:'+p.stderr[-4000:]);return json.loads(p.stdout)

def source_witness(supp,cs):
    from mcct_general4 import knowledge as k
    need(m.sha(Path(supp).read_bytes())==k.j.PIN,'SUPPLEMENTARY_PIN');prefix='supplementary-r001/ucm-r049-kit/'
    with tempfile.TemporaryDirectory(prefix='mcct-t6r4-ucm-') as tmp:
        d=Path(tmp);src=d/'src';src.mkdir()
        with zipfile.ZipFile(supp) as z:
            manifest=z.read(prefix+'KIT-MANIFEST.json');need(m.sha(manifest)==k.KIT_PIN,'KIT_PIN');rows=json.loads(manifest)['members'];paths=k.extract_prefix(z,prefix+'src/',src);expected={x['path'][4:]:(x['sha256'],x['bytes']) for x in rows if x['path'].startswith('src/')};need(paths==set(expected) and all((m.sha((src/n).read_bytes()),(src/n).stat().st_size)==v for n,v in expected.items()),'UCM_SOURCE_INVENTORY')
        env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C','PYTHONPATH':os.pathsep.join((str(src),str(ROOT)))};p=subprocess.run([sys.executable,'-B','-m','mcct_substrate6r4.source_witness'],input=m.canonical(cs),cwd=d,env=env,capture_output=True,timeout=120);need(p.returncode==0,'SOURCE_DONOR:'+p.stderr.decode(errors='replace')[-3000:]);return {'verified_source_files':len(paths),'native_core_sha256':m.sha((src/'ucm/native_core.py').read_bytes()),'records':json.loads(p.stdout)}

def qualify(d,supp,private,authorized):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','HOST');d=prev.external(d);d.mkdir(parents=True,exist_ok=False);sys.setrecursionlimit(10000)
    save(d/'environment.json',base.metadata());dr=r3.donor(supp);save(d/'ucm-donor.json',dr);cs=m.roster(dr);save(d/'roster.json',cs);save(d/'source-witness.json',source_witness(supp,cs));images=build(d/'build');save(d/'images.json',images)
    with tempfile.TemporaryDirectory(prefix='mcct-t6r4-') as tmp:
        work=Path(tmp);deps,records=bind(private,work/'donor',('UGK',));save(d/'ugk-donor.json',records);state=work/'fixture-genesis';p=worker(deps['UGK'],state,'setup',state);need(p.returncode==0,'UGK_SETUP:'+p.stderr[-3000:]);p=worker(deps['UGK'],state,'run',d);(d/'worker.log').write_text(p.stdout+p.stderr);print(p.stdout,flush=True);need(p.returncode==0,'UGK_FIXTURE:'+p.stderr[-4000:]);s=verify_worker(deps['UGK'],state,d)
    save(d/'summary.json',s);subject={'source_manifest':m.blob((ROOT/'SHA256SUMS').read_bytes()),'images':images,'roster':m.blob((d/'roster.json').read_bytes()),'ugk_donor':load(d/'ugk-donor.json'),'ucm_donor':{k:v for k,v in dr.items() if k!='records'},**m.BOUND};sr=m.root('MCCT.T6R4.SUBJECT.V1',subject)
    correspondence={'subject_root':sr,'cases':[{'id':r['id'],'actual':r['actual'],'disposition':r['disposition'],'stage_status':[p['status'] for p in r['stages']]} for r in load(d/'cases.json')],'publication_bytes':{p.name:m.blob(p.read_bytes()) for p in sorted((d/'published').iterdir())},'summary':s};cr=m.root('MCCT.T6R4.CORRESPONDENCE.V1',correspondence)
    occurrence={'correspondence_root':cr,'environment':load(d/'environment.json'),'artifacts':{p.relative_to(d).as_posix():m.sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file()}};save(d/'identity.json',{'subject':subject,'subject_root':sr,'correspondence':correspondence,'correspondence_root':cr,'occurrence':occurrence,'occurrence_root':m.root('MCCT.T6R4.OCCURRENCE.V1',occurrence)});base.seal(d);return s

def verify(d,supp,private):
    d=Path(d).resolve();count=base.check_manifest(d);sys.setrecursionlimit(10000);dr=r3.donor(supp);need(dr==load(d/'ucm-donor.json'),'DONOR_REPLAY');need(m.roster(dr)==load(d/'roster.json'),'ROSTER_REPLAY');need(source_witness(supp,load(d/'roster.json'))==load(d/'source-witness.json'),'SOURCE_DONOR_REPLAY');images=load(d/'images.json')
    for lane in m.LANES:
        im,_=m.make(lane);ld=d/'build'/lane;need(im==load(ld/'image.json'),'CHECKED_IMAGE');a=direct.build(im)[0];b=boot.ref.build(im)[0];need(a==(ld/'direct.elf').read_bytes() and b==(ld/'reconstructed.elf').read_bytes() and images[lane]=={'direct':m.blob(a),'reconstructed':m.blob(b)},'EXECUTABLE_REGENERATION')
    with tempfile.TemporaryDirectory(prefix='mcct-t6r4-replay-') as tmp:
        work=Path(tmp);deps,records=bind(private,work/'donor',('UGK',));need(records==load(d/'ugk-donor.json'),'UGK_DONOR');s=verify_worker(deps['UGK'],work/'unused-genesis',d)
    need(s==load(d/'summary.json'),'SUMMARY');ids=load(d/'identity.json');sub=ids['subject'];cor=ids['correspondence'];occ=ids['occurrence'];need(sub['source_manifest']==m.blob((ROOT/'SHA256SUMS').read_bytes()) and sub['images']==images and sub['roster']==m.blob((d/'roster.json').read_bytes()) and sub['ugk_donor']==load(d/'ugk-donor.json') and sub['ucm_donor']=={k:v for k,v in dr.items() if k!='records'} and m.root('MCCT.T6R4.SUBJECT.V1',sub)==ids['subject_root'],'SUBJECT');need(cor['subject_root']==ids['subject_root'] and cor['summary']==s and cor['cases']==[{'id':r['id'],'actual':r['actual'],'disposition':r['disposition'],'stage_status':[p['status'] for p in r['stages']]} for r in load(d/'cases.json')] and cor['publication_bytes']=={p.name:m.blob(p.read_bytes()) for p in sorted((d/'published').iterdir())} and m.root('MCCT.T6R4.CORRESPONDENCE.V1',cor)==ids['correspondence_root'],'CORRESPONDENCE');need(occ['correspondence_root']==ids['correspondence_root'] and m.root('MCCT.T6R4.OCCURRENCE.V1',occ)==ids['occurrence_root'] and set(occ['artifacts'])=={p.relative_to(d).as_posix() for p in d.rglob('*') if p.is_file() and p.name not in ('identity.json','SHA256SUMS')} and all(m.sha((d/n).read_bytes())==h for n,h in occ['artifacts'].items()),'OCCURRENCE')
    return {'status':'PASS_WITH_RETAINED_FIXTURE_HOLD','evidence_files':count,'archived_binaries_executed':0,**s}
