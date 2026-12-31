"""Fresh ordinary qualification and passive exact byte-level replay.

Only the fixed, source-bound fixture roster is executed. No archived binary,
private receipt body or foreign object is executed or added to the evidence.
"""
import hashlib, json, platform, struct, subprocess, sys
from pathlib import Path
from mcct_boot4 import campaign as base
from mcct_boot4r3 import campaign as prior, model as old
from mcct_general2 import frontend as f, native, reference as ir, source_oracle as oracle
from mcct_general3 import direct
from . import model as m, reference as ref

BOUND=m.BOUND; ROOT=m.ROOT; sha=base.sha; save=base.save; load=base.load; need=base.need
SEED_LANES=('direct','gcc','clang')
GEN_LANES=('gen1','gen2')
NATIVE_CASES=('native_compiled','historical_direct','gcc','clang')
INTERP=('independent_source','checked_ir')


def blobid(b):return {'bytes':len(b),'sha256':sha(b)}
def desc(v):
    if v['status']=='COMPUTED' and 'output_hex' in v:return {'status':'COMPUTED',**blobid(bytes.fromhex(v['output_hex']))}
    return v.copy()

def put_blob(d,b):return prior.blob(d,b)
def read_blob(d,b):return prior.readblob(d,b)

def binary(p,b):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o755);return p

def save_hold(d,record):
    save(d/'hold.json',record);base.seal(d)
    raise ValueError('WITNESS_HOLD:'+str(record.get('program',record.get('id','unknown'))))


def build_seed(d,conventional=False):
    """Emit the source-bound seeds. This function does not execute them."""
    d.mkdir(parents=True,exist_ok=False);res={k:{} for k in SEED_LANES if k=='direct' or conventional}
    for stage in m.STAGES:
        im=m.image(stage);sd=d/stage;sd.mkdir();save(sd/'image.json',im)
        p=direct.write(im,sd/'direct');res['direct'][stage]=p
        binary(d/(stage+'.elf'),p.read_bytes())
        if conventional:
            for k in ('gcc','clang'):res[k][stage]=native.build(im,sd/k,k)
    return res


def stage_observe(paths,lane,stage,raw):
    p=paths[stage]
    return native.run(p,raw) if lane in ('gcc','clang') else direct.run(p,raw,'rec_ru')


def expected_compile(ss,cfg,im):
    objects=[]
    for s in ss:
        v=old.object_reference(s);need(v['status']=='COMPUTED','SOURCE_OBJECT_REFERENCE');objects.append(old.raw(v))
    fr=old.frame(objects,cfg['entry']);v=old.link_reference(fr);need(v['status']=='COMPUTED','LINK_REFERENCE')
    linked=old.raw(v);req=m.request(linked,cfg);elf,meta=ref.build(im)
    return objects,fr,linked,req,elf,meta


def compile_record(d,ss,cfg,im):
    objs,fr,ln,req,elf,meta=expected_compile(ss,cfg,im)
    rec={'image_root':im['image_root'],'sources':[put_blob(d,s) for s in ss],
         'objects':[put_blob(d,o) for o in objs],'frame':put_blob(d,fr),'linked':put_blob(d,ln),
         'backend_request':put_blob(d,req),'elf':put_blob(d,elf),'machine_layout':meta,
         'entry':cfg['entry'],'limits':cfg['limits'],'observations':{}}
    return rec,(objs,fr,ln,req,elf,meta)


def compile_lane(d,name,ss,cfg,paths,lane,rec,expected):
    """Only fresh native outputs cross the stage boundary; reference is comparison-only."""
    objs,fr,ln,req,elf,_=expected;produced=[];observations=[]
    for s,x in zip(ss,objs):
        v=stage_observe(paths,lane,'object',s);observations.append(desc(v))
        if v!=old.computed(x):save_hold(d,{'program':name,'lane':lane,'stage':'object','observed':desc(v),'expected':desc(old.computed(x))})
        produced.append(old.raw(v))
    frame=old.frame(produced,cfg['entry']);need(frame==fr,'FRAME')
    v=stage_observe(paths,lane,'link',frame)
    if v!=old.computed(ln):save_hold(d,{'program':name,'lane':lane,'stage':'link','observed':desc(v),'expected':desc(old.computed(ln))})
    actual_req=m.request(old.raw(v),cfg);need(actual_req==req,'REQUEST')
    o=stage_observe(paths,lane,'backend',actual_req)
    if o!=old.computed(elf):
        if o['status']=='COMPUTED':put_blob(d,old.raw(o))
        save_hold(d,{'program':name,'lane':lane,'stage':'backend','observed':desc(o),'expected':desc(old.computed(elf))})
    rec['observations'][lane]={'objects':observations,'linked':desc(v),'elf':desc(o),'match':True}
    return old.raw(o)


def expected_obs(rec):
    return {'objects':[{'status':'COMPUTED',**x} for x in rec['objects']],
            'linked':{'status':'COMPUTED',**rec['linked']},'elf':{'status':'COMPUTED',**rec['elf']},'match':True}


def program_images():
    return {n:m.program_contract(n,ss,cfg) for n,(ss,cfg) in m.programs().items()}


def case_row(c,obs):
    return {'id':c['id'],'program':c['program'],'input':blobid(c['raw']),'private':c['private'],
            'expected':desc(c['expected']),'source_ir':c['source_ir'],'observations':{k:desc(v) for k,v in obs.items()},
            'match':all(v==c['expected'] for v in obs.values())}


def summary(records,rows,gens,supp):
    return {'schema':'mcct.bootstrap4.native-backend.qualification.v1',
            'status':'PASS_BOUNDED' if all(r['match'] for r in rows) and all(o['match'] for r in records.values() for o in r['observations'].values()) else 'HELD_WITNESS_DISAGREEMENT',
            'programs':len(records),'compile_lanes':sum(len(r['observations']) for r in records.values()),
            'object_executions':sum(len(r['objects'])*len(r['observations']) for r in records.values()),
            'link_executions':sum(len(r['observations']) for r in records.values()),
            'backend_executions':sum(len(r['observations']) for r in records.values()),
            'cases':len(rows),'matching_cases':sum(r['match'] for r in rows),
            'native_case_observations':sum(len(set(r['observations'])&set(NATIVE_CASES)) for r in rows),
            'interpreter_observations':sum(len(set(r['observations'])&set(INTERP)) for r in rows),
            'private_cases':sum(r['private'] for r in rows),'supplementary_sha256':sha(Path(supp).read_bytes()) if supp else None,
            'compiler_stage_fixed_points':gens,'full_compiler_stage_reconstruction':True,
            'independent_trust_root':'NOT_ESTABLISHED','adversarial_campaign':False,**BOUND}


def identities(d,records,rows,s):
    subject={'schema':'mcct.bootstrap4.native-backend.subject.v1','source_manifest_sha256':sha((ROOT/'SHA256SUMS').read_bytes()),
             'programs':{k:{a:r[a] for a in ('image_root','sources','objects','frame','linked','backend_request','elf','entry','limits')} for k,r in records.items()},
             'cases':[{k:r[k] for k in ('id','program','input','private','expected','source_ir')} for r in rows],
             'supplementary_sha256':s['supplementary_sha256'],**BOUND}
    sr=f.root('MCCT.BOOT4.NATIVE.SUBJECT.V1',subject)
    corr={'schema':'mcct.bootstrap4.native-backend.correspondence.v1','subject_root':sr,
          'compile_observations':{k:r['observations'] for k,r in records.items()},'cases':rows,'summary':s}
    cr=f.root('MCCT.BOOT4.NATIVE.CORRESPONDENCE.V1',corr)
    omit={'SHA256SUMS','identity.json','verification.json','REVIEW-HANDOFF.md','unit-tests.log','git-revision.json'}
    occ={'schema':'mcct.bootstrap4.native-backend.occurrence.v1','correspondence_root':cr,'environment':load(d/'environment.json'),
         'artifacts':{p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file() and p.name not in omit}}
    return {'subject':subject,'subject_root':sr,'correspondence':corr,'correspondence_root':cr,
            'occurrence':occ,'occurrence_root':f.root('MCCT.BOOT4.NATIVE.OCCURRENCE.V1',occ)}


def qualify(d,supp,authorized):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED')
    need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST')
    d=Path(d);d.mkdir(parents=True,exist_ok=False)
    oldrec=sys.getrecursionlimit();sys.setrecursionlimit(10000)
    try:
        save(d/'environment.json',{**base.metadata(),'python_recursion_limit':10000,'prior_python_recursion_limit':oldrec})
        programs=m.programs();images=program_images();records={};exps={};rows=[]
        for n,(ss,cfg) in programs.items():
            records[n],exps[n]=compile_record(d,ss,cfg,images[n][0])
        save(d/'programs.json',records)
        paths=build_seed(d/'seed',True)
        # Native generation one is independently reproduced from each seed lane.
        gen1={};gen2={}
        for n in m.STAGES:
            ss,cfg=programs[n];rec=records[n];ex=exps[n];im=images[n][0]
            for lane in SEED_LANES:
                b=compile_lane(d,n,ss,cfg,paths[lane],lane,rec,ex)
                if lane=='direct':gen1[n]=binary(d/'gen1'/(n+'.elf'),b)
            print('seed reconstruction',n,len(ex[4]),'PASS',file=sys.stderr,flush=True)
        save(d/'programs.json',records)
        # Reconstruct all stages from generation one, not the hosted seed.
        for n in m.STAGES:
            ss,cfg=programs[n];rec=records[n];b=compile_lane(d,n,ss,cfg,gen1,'gen1',rec,exps[n]);gen2[n]=binary(d/'gen2'/(n+'.elf'),b)
            need(b==gen1[n].read_bytes(),'NATIVE_FIXED_POINT')
        print('all three generation-one -> generation-two fixed points PASS',file=sys.stderr,flush=True)
        # Third native reconstruction through a shell-only opaque framing path.
        shell=d/'shell-rebuild'
        p=subprocess.run(['sh',str(ROOT/'tools/hlir-native-rebuild.sh'),'--authorize-fixture-execution',str((d/'gen2').resolve()),str(shell.resolve())],capture_output=True,timeout=120)
        save(d/'shell-rebuild.json',{'returncode':p.returncode,'stdout':p.stdout.decode('utf8','replace'),'stderr':p.stderr.decode('utf8','replace')})
        need(p.returncode==0,'SHELL_REBUILD')
        for n in m.STAGES:need((shell/(n+'.elf')).read_bytes()==gen2[n].read_bytes(),'SHELL_FIXED_POINT')
        # Every application is compiled by three initial seeds and the fully
        # native generation-two compiler. The stage programs additionally have
        # the generation-one comparison above.
        native_subjects={}
        for n,(ss,cfg) in programs.items():
            rec=records[n];ex=exps[n]
            if n not in m.STAGES:
                for lane in SEED_LANES:compile_lane(d,n,ss,cfg,paths[lane],lane,rec,ex)
            b=compile_lane(d,n,ss,cfg,gen2,'gen2',rec,ex)
            native_subjects[n]=binary(d/'compiled'/(n+'.elf'),b)
            if n in m.STAGES:need(b==gen2[n].read_bytes(),'GEN3_FIXED_POINT')
            save(d/'programs.json',records)
            print('compiled',n,'PASS',file=sys.stderr,flush=True)
        # Separate conventional subject witnesses; preserve actual generated C
        # source and executable artifacts. Only programs in the fixed case roster.
        cases=m.roster(supp);subjects={}
        for n in sorted({c['program'] for c in cases}):
            im=images[n][0];sd=d/'witness'/n;sd.mkdir(parents=True)
            subjects[n]={'native_compiled':native_subjects[n],'historical_direct':direct.write(im,sd/'direct')}
            for lane in ('gcc','clang'):subjects[n][lane]=native.build(im,sd/lane,lane)
        for i,c in enumerate(cases,1):
            n=c['program'];im,source=images[n];ret=direct.returns(im)
            obs={k:direct.run(subjects[n][k],c['raw'],ret) for k in ('native_compiled','historical_direct')}
            obs.update({k:native.run(subjects[n][k],c['raw']) for k in ('gcc','clang')})
            if c['source_ir']:obs.update(independent_source=oracle.execute(source,c['raw']),checked_ir=ir.evaluate(im,c['raw']))
            row=case_row(c,obs);rows.append(row);save(d/'cases.json',rows)
            if not row['match']:save_hold(d,row)
            if i%20==0 or i==len(cases):print(f'behavior cases {i}/{len(cases)} PASS',file=sys.stderr,flush=True)
        gens={n:{'bytes':gen1[n].stat().st_size,'sha256':sha(gen1[n].read_bytes()),'gen1_gen2_gen3_equal':True,'shell_rebuild_equal':True,'diverse_seed_equal':True} for n in m.STAGES}
        s=summary(records,rows,gens,supp);save(d/'summary.json',s);save(d/'identity.json',identities(d,records,rows,s));base.seal(d);return s
    finally:sys.setrecursionlimit(oldrec)


def verify(d,supp=None):
    """Regenerate every candidate ELF without executing an archived executable."""
    d=Path(d);nfiles=base.check_manifest(d);records=load(d/'programs.json');rows=load(d/'cases.json');programs=m.programs();images=program_images()
    need(set(records)==set(programs),'PROGRAM_ROSTER')
    used=set();gens={}
    for n,(ss,cfg) in programs.items():
        im=images[n][0];objects,fr,ln,req,elf,meta=expected_compile(ss,cfg,im)
        rec=records[n];expected={'image_root':im['image_root'],'sources':[blobid(x) for x in ss],
            'objects':[blobid(x) for x in objects],'frame':blobid(fr),'linked':blobid(ln),
            'backend_request':blobid(req),'elf':blobid(elf),'machine_layout':meta,'entry':cfg['entry'],'limits':cfg['limits']}
        for key,values in [('sources',ss),('objects',objects)]:
            for x,v in zip(values,rec[key]):need(read_blob(d,v)==x,'BLOB_'+key);used.add(v['sha256'])
        for key,x in [('frame',fr),('linked',ln),('backend_request',req),('elf',elf)]:
            need(read_blob(d,rec[key])==x,'BLOB_'+key);used.add(rec[key]['sha256'])
        expected['observations']={k:expected_obs(expected) for k in (*SEED_LANES,*GEN_LANES) if k!='gen1' or n in m.STAGES}
        need(expected==rec,'COMPILE_CORRESPONDENCE:'+n)
        need((d/'compiled'/(n+'.elf')).read_bytes()==elf,'EXACT_ELF:'+n)
        if n in m.STAGES:
            for g in ('gen1','gen2','shell-rebuild'):need((d/g/(n+'.elf')).read_bytes()==elf,'GENERATION_ELF')
            gens[n]={'bytes':len(elf),'sha256':sha(elf),'gen1_gen2_gen3_equal':True,'shell_rebuild_equal':True,'diverse_seed_equal':True}
            sd=d/'seed'/n;need(load(sd/'image.json')==im,'SEED_IMAGE');verify_hosted(sd,im)
            need((d/'seed'/(n+'.elf')).read_bytes()==(sd/'direct/entry.elf').read_bytes(),'SEED_COPY')
    need({p.name for p in (d/'blobs').iterdir()}==used,'BLOB_INVENTORY')
    cases=m.roster(supp);need(len(cases)==len(rows),'CASE_ROSTER')
    for n in sorted({c['program'] for c in cases}):verify_hosted(d/'witness'/n,images[n][0])
    for c,r in zip(cases,rows):
        lanes=(*NATIVE_CASES,*(INTERP if c['source_ir'] else ()))
        need(r==case_row(c,{k:c['expected'] for k in lanes}),'CASE_CORRESPONDENCE:'+c['id'])
    s=summary(records,rows,gens,supp);need(s==load(d/'summary.json'),'SUMMARY');need(identities(d,records,rows,s)==load(d/'identity.json'),'IDENTITY')
    return {'status':'PASS','manifest_entries':nfiles,'candidate_elf_regenerations':len(records),'seed_direct_regenerations':3,
            'case_records':len(rows),'archived_execution':False,**BOUND}


def verify_hosted(sd,im):
    elf,frags,receipt=direct.build(im)
    need((sd/'direct/entry.elf').read_bytes()==elf and load(sd/'direct/build.json')==receipt,'HOSTED_DIRECT_REBUILD')
    for fragment in frags:need(load(sd/'direct'/(fragment['name']+'.fragment.json'))==fragment,'HOSTED_FRAGMENT')
    for lane in ('gcc','clang'):
        for name,text in native.emit(im).items():need((sd/lane/name).read_bytes()==text.encode('ascii'),'C_SOURCE_REBUILD')
