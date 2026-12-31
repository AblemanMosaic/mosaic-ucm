"""Bounded semantic bootstrap qualification and passive verification."""
import sys,platform
from pathlib import Path
from mcct_boot4 import campaign as prior
from mcct_boot4r2 import semantic as s
from mcct_general2 import frontend as f, native, reference as ir, source_oracle as oracle
from mcct_general3 import direct
ROOT=s.ROOT;BOUND=s.BOUND
save=prior.save;load=prior.load;sha=prior.sha;need=prior.need
NATIVE=('direct_elf','gcc','clang')
INTERP=('independent_source_execution','checked_ir_execution')

def build(d):
    im,_=s.make();d.mkdir(parents=True,exist_ok=False);save(d/'image.json',im);return direct.write(im,d/'direct')

def reduced(v):
    if v['status']=='COMPUTED':
        b=bytes.fromhex(v['output_hex']);return {'status':'COMPUTED','bytes':len(b),'sha256':sha(b),'tokens':int.from_bytes(b[:8],'little')}
    return v

def expected(case):
    raw=case['raw'];x=s.reference(raw);o=s.oracle_accept(raw)
    need(o is not None and o==(x['status']=='COMPUTED'),'HOSTED_SOURCE_JUDGMENT_DISAGREEMENT:'+case['id'])
    return {'id':case['id'],'source_file':case['file'],'input_sha256':sha(raw),'input_bytes':len(raw),'static_expected':reduced(x),'separate_source_static_accepts':o},x

def summarize(rows,control):
    return {'schema':'mcct.bootstrap4.semantic.qualification.v1','status':'PASS_BOUNDED_WITH_RESOURCE_HOLD' if all(r['match'] for r in rows) and control['disposition']=='HELD_RESOURCE_BOUNDARY' else 'HELD_WITNESS_DISAGREEMENT','cases':len(rows),'matches':sum(r['match'] for r in rows),'accepted':sum(r['static_expected']['status']=='COMPUTED' for r in rows),'refused':sum(r['static_expected']['status']=='REFUSED' for r in rows),'native_observations':sum(len(set(r['observations'])&set(NATIVE)) for r in rows),'interpreter_observations':sum(len(set(r['observations'])&set(INTERP)) for r in rows),'separate_static_judgments':len(rows),'resource_controls':1,'resource_control_disposition':control['disposition'],'live_effect_grants':0,**BOUND}

def identities(d,rows,control,summary):
    im,_=s.make()
    subject={'schema':'mcct.bootstrap4.semantic.subject.v1','source_files':{p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in (s.SOURCE, ROOT/'fixtures/maturity4r1/scan.hlir',ROOT/'fixtures/maturity4r1/decl.hlir')},'image_root':im['image_root'],'direct_elf':sha((d/'direct/entry.elf').read_bytes()),'roster':[{k:r[k] for k in ('id','input_sha256','input_bytes')} for r in [*rows,control]],**BOUND}
    sr=f.root('MCCT.BOOT4.SEMANTIC.SUBJECT.V1',subject)
    # Full observation records are separately committed in the occurrence.
    corr={'schema':'mcct.bootstrap4.semantic.correspondence.v1','subject_root':sr,'cases':rows,'resource_control':control,'summary':summary}
    cr=f.root('MCCT.BOOT4.SEMANTIC.CORRESPONDENCE.V1',corr)
    omit={'SHA256SUMS','identity.json','REVIEW-HANDOFF.md','unit-tests.log','verification.json','parent-verification.json'}
    occ={'schema':'mcct.bootstrap4.semantic.occurrence.v1','correspondence_root':cr,'environment':load(d/'environment.json'),'artifacts':{p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file() and p.name not in omit}}
    return {'subject':subject,'subject_root':sr,'correspondence':corr,'correspondence_root':cr,'occurrence':occ,'occurrence_root':f.root('MCCT.BOOT4.SEMANTIC.OCCURRENCE.V1',occ)}

def qualify(d,authorized):
    # A host interpreter envelope is not a source-language resource amendment.
    previous=sys.getrecursionlimit();sys.setrecursionlimit(10000)
    try:return _qualify(d,authorized,previous)
    finally:sys.setrecursionlimit(previous)

def _qualify(d,authorized,previous):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST')
    p=build(d);im,src=s.make();save(d/'environment.json',{**prior.metadata(),'python_recursion_limit':sys.getrecursionlimit(),'prior_python_recursion_limit':previous});g=native.build(im,d/'gcc','gcc');c=native.build(im,d/'clang','clang');rows=[];raws=[]
    def observe(raw):return {'direct_elf':direct.run(p,raw,'rec_ru'),'gcc':native.run(g,raw),'clang':native.run(c,raw),'independent_source_execution':oracle.execute(src,raw),'checked_ir_execution':ir.evaluate(im,raw)}
    for case in s.roster():
        row,x=expected(case);raw=case['raw'];obs=observe(raw);match=all(v==x for v in obs.values());row.update(observations={k:reduced(v) for k,v in obs.items()},match=match);rows.append(row);raws.append({'id':case['id'],'raw_hex':raw.hex(),'expected':x,'observations':obs})
        print(case['id'], 'PASS' if match else 'HELD',flush=True,file=sys.stderr)
        if not match:
            save(d/'cases.json',rows);save(d/'raw-observations.json',raws);save(d/'summary.json',{'status':'HELD_WITNESS_DISAGREEMENT','first':case['id'],**BOUND});prior.seal(d);return load(d/'summary.json')
    case=s.resource_case();control,x=expected(case);obs=observe(case['raw']);native_hold={'status':'RESOURCE_HELD','reason':'CALL_DEPTH'};host_hold={'status':'ENVIRONMENT_FAILURE','reason':'HOST_RESOURCE'}
    ok=x['status']=='COMPUTED' and all(obs[k]==native_hold for k in NATIVE) and all(obs[k]==native_hold for k in INTERP)
    control.update(observations={k:reduced(v) for k,v in obs.items()},disposition='HELD_RESOURCE_BOUNDARY' if ok else 'HELD_WITNESS_DISAGREEMENT')
    raws.append({'id':case['id'],'raw_hex':case['raw'].hex(),'expected':x,'observations':obs})
    save(d/'cases.json',rows);save(d/'resource-control.json',control);save(d/'raw-observations.json',raws);summary=summarize(rows,control);save(d/'summary.json',summary);save(d/'identity.json',identities(d,rows,control,summary));prior.seal(d);return summary

def verify(d):
    count=prior.check_manifest(d);im,_=s.make();need(load(d/'image.json')==im,'IMAGE_REBUILD');elf,frags,receipt=direct.build(im);need((d/'direct/entry.elf').read_bytes()==elf,'ELF_REBUILD');need(load(d/'direct/build.json')==receipt,'BUILD_REBUILD')
    for frag in frags:need(load(d/'direct'/(frag['name']+'.fragment.json'))==frag,'FRAGMENT_REBUILD')
    for cc in ('gcc','clang'):
        for name,text in native.emit(im).items():need((d/cc/name).read_bytes()==text.encode('ascii'),'C_REBUILD')
    rows=load(d/'cases.json');raws=load(d/'raw-observations.json');roster=s.roster();need(len(rows)==len(roster) and len(raws)==len(roster)+1,'CASE_COUNT')
    for i,case in enumerate(roster):
        row,x=expected(case);obs={k:x for k in (*NATIVE,*INTERP)};row.update(observations={k:reduced(v) for k,v in obs.items()},match=True);need(rows[i]==row and raws[i]=={'id':case['id'],'raw_hex':case['raw'].hex(),'expected':x,'observations':obs},'CASE_CORRESPONDENCE:'+case['id'])
    control=load(d/'resource-control.json');case=s.resource_case();exp,x=expected(case);obs=raws[-1]['observations'];need(set(obs)==set((*NATIVE,*INTERP)),'CONTROL_OBSERVATIONS');native_hold={'status':'RESOURCE_HELD','reason':'CALL_DEPTH'};host_hold={'status':'ENVIRONMENT_FAILURE','reason':'HOST_RESOURCE'};need(x['status']=='COMPUTED' and all(obs[k]==native_hold for k in NATIVE) and all(obs[k]==native_hold for k in INTERP),'RESOURCE_CONTROL');exp.update(observations={k:reduced(v) for k,v in obs.items()},disposition='HELD_RESOURCE_BOUNDARY');need(exp==control and raws[-1]=={'id':case['id'],'raw_hex':case['raw'].hex(),'expected':x,'observations':obs},'RESOURCE_CONTROL_RECORD')
    summary=summarize(rows,control);need(summary==load(d/'summary.json'),'SUMMARY');need(identities(d,rows,control,summary)==load(d/'identity.json'),'IDENTITIES');return {'status':'PASS','manifest_entries':count,'bounded_matches':len(rows),'resource_holds':1,'direct_elf_rebuilds':1,'archived_execution':False,**BOUND}
