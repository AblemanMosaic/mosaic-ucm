"""Fixed-source, ordinary B7 qualification; no adversarial or live occurrence."""
import hashlib, json, os, platform, shutil, struct, subprocess, sys
from pathlib import Path
from mcct_boot4 import campaign as base
from mcct_boot4r4 import campaign as prior, model as m, reference as ref
from mcct_general2 import frontend as f, source_oracle as oracle
from mcct_general3 import direct
from . import seed, runtime_audit as audit
ROOT=seed.ROOT;BOUND=m.BOUND;save=base.save;load=base.load;need=base.need;sha=base.sha;blob=prior.blobid;desc=prior.desc
LANES=('direct','source-gcc','source-clang')
GENERATIONS=('direct-g1','source-gcc-g1','source-clang-g1','g2','g3')

def spec():return load(ROOT/'spec/maturity4r5-abi.json')

def invoke(args,timeout=180):
    p=subprocess.run([str(x) for x in args],capture_output=True,timeout=timeout,env={**os.environ,'LC_ALL':'C'})
    return p,{'argv':[str(x) for x in args],'returncode':p.returncode,'stdout':p.stdout.decode('utf8','replace'),'stderr':p.stderr.decode('utf8','replace')}

def metadata():
    tools={}
    for n in ('sh','dirname','basename','mkdir','wc','cat','chmod','cmp','gcc','clang','objdump','readelf','ld','as','python3'):
        p=shutil.which(n);need(p,'MISSING_'+n);r=Path(p).resolve();tools[n]={'path':p,'resolved':str(r),**blob(r.read_bytes())}
    return {**base.metadata(),'tool_identity':tools,'host_transitive_closure':'NOT_ESTABLISHED','shell_printf':'builtin per POSIX transport; shell implementation bound','python_executable':blob(Path(sys.executable).resolve().read_bytes())}

def inventory():
    return {'stages':{n:{'files':{('fixtures/'+p):blob((ROOT/'fixtures'/p).read_bytes()) for p in paths},'config':seed.source_set(n)[1]} for n,(paths,_,_) in seed.STAGES.items()},'transport':blob((ROOT/'tools/hlir-native-rebuild.sh').read_bytes()),'runtime_template':blob((ROOT/'fixtures/maturity4r4/runtime-template.json').read_bytes()),'source_oracle':blob((ROOT/'mcct_general2/source_oracle.py').read_bytes()),'source_seed_lowering_and_runtime':blob((ROOT/'mcct_boot4r5/seed.py').read_bytes()),'dependencies':spec()['ordinary_native_reconstruction'],'standing':'INFORMATION_ONLY','authority_effect':'NONE'}

def frame(objects,entry):
    def name(x):return x.encode('ascii').ljust(32,b'\0')
    return b'MCCTREQ1'+name(entry[0])+name(entry[1])+struct.pack('<Q',len(objects))+b''.join(struct.pack('<Q',len(x))+x for x in objects)

def request(linked,cfg):return b'MCCTGEN1'+struct.pack('<6Q',*(cfg['limits'][k] for k in seed.KEYS))+linked

def expect(ss,cfg):
    im=f.link([f.compile_module(s) for s in ss],cfg)
    return prior.expected_compile(ss,cfg,im),direct.returns(im)

def compile_actual(paths,ss,cfg,expected):
    objs,fr,ln,req,elf,_=expected
    def run(stage,raw):
        out=direct.run(paths/(stage+'.elf'),raw,'rec_ru');need(out['status']=='COMPUTED','STAGE_'+stage+':'+str(out)[:150]);return bytes.fromhex(out['output_hex'])
    observed=[run('object',s) for s in ss];need(observed==objs,'OBJECT_MISMATCH')
    framed=frame(observed,cfg['entry']);need(framed==fr,'FRAME_MISMATCH')
    linked=run('link',framed);need(linked==ln,'LINK_MISMATCH')
    req2=request(linked,cfg);need(req2==req,'REQUEST_MISMATCH')
    native=run('backend',req2);need(native==elf,'ELF_MISMATCH');return native

def stage_record(d,n,cfg,expected,mode):
    objs,fr,ln,req,elf,_=expected
    work=d/('work-'+n)
    for i,x in enumerate(objs,1):need((work/(str(i)+'.obj')).read_bytes()==x,'NATIVE_OBJECT')
    for name,b in [('link.req',fr),('linked.bin',ln),('backend.req',req)]:need((work/name).read_bytes()==b,'NATIVE_STAGE_'+name)
    actual=(d/(n+'.elf')).read_bytes();need(actual==elf,'NATIVE_ELF')
    need(blob(actual)==spec()['expected_fixed_points'][n],'R004_FIXED_POINT')
    return {'objects':[blob(x) for x in objs],'frame':blob(fr),'linked':blob(ln),'request':blob(req),'elf':blob(actual),'runtime':audit.inspect_elf(actual,cfg['limits'],mode)}

def template_replay(d):
    p,log=invoke([sys.executable,'-B',ROOT/'tools/render-native-backend-source.py','--out',d]);need(p.returncode==0,'TEMPLATE_REGENERATION')
    names=sorted(x.name for x in (ROOT/'fixtures/maturity4r4').iterdir() if x.is_file());need(names==sorted(x.name for x in d.iterdir()),'TEMPLATE_INVENTORY')
    rows={}
    for n in names:
        b=(d/n).read_bytes();need(b==(ROOT/'fixtures/maturity4r4'/n).read_bytes(),'TEMPLATE_SOURCE_'+n);rows[n]=blob(b)
    return rows,log

def identity(d,s,cases,programs,gens):
    # Stable subject: source, exact expected fixed points and case inputs/outcomes.
    sub={'manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'inventory':inventory(),'fixed_points':spec()['expected_fixed_points'],'programs':{n:r['expected_elf'] for n,r in programs.items()},'cases':[{k:r[k] for k in ('id','program','input','expected','private')} for r in cases],'supplementary_sha256':s['supplementary_sha256'],**BOUND}
    cr={'subject_root':f.root('MCCT.BOOT4.TRUST.SUBJECT.V1',sub),'generations':gens,'programs':programs,'cases':cases,'summary':s}
    # Host-specific receipts and compiled C seed binaries are occurrence evidence.
    occ={'correspondence_root':f.root('MCCT.BOOT4.TRUST.CORR.V1',cr),'environment':load(d/'environment.json'),'files':{p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file() and p.name not in ('SHA256SUMS','identity.json','verification.json','REVIEW-HANDOFF.md','unit-tests.log','git-revision.json')}}
    return {'subject':sub,'subject_root':f.root('MCCT.BOOT4.TRUST.SUBJECT.V1',sub),'correspondence':cr,'correspondence_root':f.root('MCCT.BOOT4.TRUST.CORR.V1',cr),'occurrence':occ,'occurrence_root':f.root('MCCT.BOOT4.TRUST.OCC.V1',occ)}

def summary(gens,programs,rows,templates,supp):
    return {'schema':'mcct.bootstrap4.trust-root.qualification.v1','status':'PASS_BOUNDED','stages':len(seed.STAGES),'initial_seed_routes':len(LANES),'native_generation_comparisons':sum(len(g) for g in gens.values()),'programs':len(programs),'application_cases':len(rows),'matching_cases':sum(r['match'] for r in rows),'application_observations':len(rows)*2,'private_cases':sum(r['private'] for r in rows),'runtime_templates':len(templates),'template_instructions':sum(t['instruction_count'] for t in templates.values()),'template_syscall_sites':sum(len(t['sites']) for t in templates.values()),'elf_runtime_audits':len(programs),'supplementary_sha256':sha(Path(supp).read_bytes()) if supp else None,'source_frontend_diversity':'ESTABLISHED_BOUNDED','native_runtime_independence':'NOT_ESTABLISHED_TEMPLATE_SHARED','trusted_parent_external_assessment':'HELD','independent_local_acceptance':'HELD','turn4_builder_disposition':'PASS_BOUNDED_NATIVE_RECONSTRUCTION','turn5_admission':'HELD_EXTERNAL_DISPOSITION','adversarial_campaign':False,**BOUND}

def qualify(d,supp,authorized):
    need(authorized,'EXPLICIT_FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');d=Path(d);d.mkdir(parents=True,exist_ok=False)
    sys.setrecursionlimit(10000);save(d/'environment.json',{**metadata(),'qualification_python_recursion_limit':10000});save(d/'inventory.json',inventory())
    # Build seed from independent frontend in fresh process, with import inventory.
    for lane in ('source-gcc','source-clang'):
        p,r=invoke([sys.executable,'-I','-B',ROOT/'tools/hlir-trust-root.py','build-source-seed','--compiler',lane[7:],'--out',d/lane]);save(d/(lane+'-build.json'),r);need(p.returncode==0,'SOURCE_SEED_'+lane)
        print(lane+' independently lowered seed built',file=sys.stderr,flush=True)
    prior.build_seed(d/'direct',False)
    program_specs=m.programs();stage_ex={}
    for n in seed.STAGES:
        ss,cfg=seed.source_set(n);need((ss,cfg)==program_specs[n],'STAGE_INVENTORY');stage_ex[n]=expect(ss,cfg)[0]
    gens={}
    for lane,out in [(x,x+'-g1') for x in LANES]+[('source-gcc-g1','g2'),('g2','g3')]:
        p,r=invoke(['sh',ROOT/'tools/hlir-native-rebuild.sh','--authorize-fixture-execution',d/lane,d/out]);save(d/(out+'.json'),r);need(p.returncode==0,'NATIVE_REBUILD_'+out)
        gens[out]={n:stage_record(d/out,n,seed.source_set(n)[1],stage_ex[n],'record') for n in seed.STAGES};save(d/'generations.json',gens)
        print(out+' all three stages match R004 fixed points',file=sys.stderr,flush=True)
    ts,log=template_replay(d/'rendered');save(d/'template-provenance.json',{'files':ts,'command':log})
    templates=audit.audit_templates(d/'runtime-audit');save(d/'runtime-audit.json',templates)
    records={};(d/'programs').mkdir();(d/'application-witness').mkdir()
    cases=m.roster(supp);case_names={c['program'] for c in cases}
    for n,(ss,cfg) in program_specs.items():
        ex,ret=expect(ss,cfg);native=compile_actual(d/'g3',ss,cfg,ex);b=d/'programs'/(n+'.elf');b.write_bytes(native);b.chmod(0o755)
        records[n]={'expected_elf':blob(ex[4]),'observed_elf':blob(native),'runtime':audit.inspect_elf(native,cfg['limits'],'scalar' if ret=='u64' else 'record'),'entry_return':ret,'source_seed_application_witness':n in case_names}
        if n in case_names:seed.build(ss,cfg,d/'application-witness'/n,'gcc')
        save(d/'programs.json',records)
        print('compiled and audited '+n,file=sys.stderr,flush=True)
    rows=[]
    for c in cases:
        n=c['program'];ret=records[n]['entry_return'];expected=c['expected'];obs={'native':direct.run(d/'programs'/(n+'.elf'),c['raw'],ret),'source-gcc':direct.run(d/'application-witness'/n/'entry.elf',c['raw'],ret)}
        row={'id':c['id'],'program':n,'input':blob(c['raw']),'private':c['private'],'expected':desc(expected),'observations':{k:desc(v) for k,v in obs.items()},'match':all(v==expected for v in obs.values())};rows.append(row);save(d/'cases.json',rows)
        if not row['match']:save(d/'hold.json',row);base.seal(d);raise ValueError('CASE_DISAGREEMENT:'+c['id'])
        if len(rows)%20==0 or len(rows)==len(cases):print(f'application cases {len(rows)}/{len(cases)}',file=sys.stderr,flush=True)
    s=summary(gens,records,rows,templates,supp);save(d/'summary.json',s);save(d/'identity.json',identity(d,s,rows,records,gens));base.seal(d);return s

def verify(d,supp=None):
    """Passive source/artifact correspondence; never execute archived seed or ELF."""
    d=Path(d);count=base.check_manifest(d);need(load(d/'inventory.json')==inventory(),'INVENTORY')
    gens={};records={};program_specs=m.programs();case_roster=m.roster(supp);case_names={c['program'] for c in case_roster}
    # Recreate independent C from original source and inspect recorded import roster.
    for lane in ('source-gcc','source-clang'):
        imports=load(d/lane/'seed-imports.json');need(imports['project_imports']==['mcct_boot4r5','mcct_boot4r5.seed','mcct_general2','mcct_general2.source_oracle'] and imports['compiler']==lane[7:] and imports['executed'] is False,'SEED_IMPORTS')
        for n in seed.STAGES:
            ss,cfg=seed.source_set(n);need((d/lane/n/'seed.c').read_bytes()==seed.emit(ss,cfg).encode('ascii'),'SEED_C_SOURCE');need(load(d/lane/n/'build.json')['returncode']==0,'SEED_BUILD_RECORD');need((d/lane/n/'entry.elf').read_bytes()==(d/lane/(n+'.elf')).read_bytes(),'SEED_ARTIFACT')
    # Rebuild original direct seed bytes without executing them.
    for n in seed.STAGES:
        elf,_,_=direct.build(m.image(n));need((d/'direct'/(n+'.elf')).read_bytes()==elf,'DIRECT_SEED')
    stage_ex={n:expect(*seed.source_set(n))[0] for n in seed.STAGES}
    for g in GENERATIONS:
        need(load(d/(g+'.json'))['returncode']==0,'REBUILD_RECORD');gens[g]={n:stage_record(d/g,n,seed.source_set(n)[1],stage_ex[n],'record') for n in seed.STAGES}
    need(load(d/'generations.json')==gens,'GENERATION_RECORDS')
    srcs={n:blob((ROOT/'fixtures/maturity4r4'/n).read_bytes()) for n in sorted(x.name for x in (ROOT/'fixtures/maturity4r4').iterdir())}
    need(load(d/'template-provenance.json')['files']==srcs and load(d/'template-provenance.json')['command']['returncode']==0,'TEMPLATE_PROVENANCE_RECORD')
    for n in srcs:need((d/'rendered'/n).read_bytes()==(ROOT/'fixtures/maturity4r4'/n).read_bytes(),'RENDERED_SOURCE')
    templates={}
    for mode,t in sorted(audit.templates().items()):
        raw=bytes.fromhex(t['template_hex']);need((d/'runtime-audit'/(mode+'.bin')).read_bytes()==raw,'TEMPLATE_BYTES');templates[mode]={'bytes':len(raw),'sha256':sha(raw),**audit.decode_sites(raw,(d/'runtime-audit'/(mode+'.disasm.txt')).read_text())}
    need(templates==load(d/'runtime-audit.json'),'TEMPLATE_AUDIT')
    for n,(ss,cfg) in program_specs.items():
        ex,ret=expect(ss,cfg);b=(d/'programs'/(n+'.elf')).read_bytes();need(b==ex[4],'PROGRAM_ELF');records[n]={'expected_elf':blob(ex[4]),'observed_elf':blob(b),'runtime':audit.inspect_elf(b,cfg['limits'],'scalar' if ret=='u64' else 'record'),'entry_return':ret,'source_seed_application_witness':n in case_names}
        if n in case_names:need((d/'application-witness'/n/'seed.c').read_bytes()==seed.emit(ss,cfg).encode('ascii') and load(d/'application-witness'/n/'build.json')['returncode']==0,'APP_WITNESS_SOURCE')
    need(records==load(d/'programs.json'),'PROGRAM_RECORDS')
    rows=[]
    for c in case_roster:
        e=desc(c['expected']);rows.append({'id':c['id'],'program':c['program'],'input':blob(c['raw']),'private':c['private'],'expected':e,'observations':{'native':e,'source-gcc':e},'match':True})
    need(rows==load(d/'cases.json'),'CASE_ROSTER');s=summary(gens,records,rows,templates,supp);need(s==load(d/'summary.json'),'SUMMARY');need(identity(d,s,rows,records,gens)==load(d/'identity.json'),'IDENTITY')
    return {'status':'PASS','manifest_entries':count,'exact_native_generation_comparisons':15,'passive_regenerated_programs':len(records),'archived_execution':False,**BOUND}
