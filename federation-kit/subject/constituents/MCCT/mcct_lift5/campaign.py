"""Fixed ordinary fixture qualification and passive evidence replay."""
import hashlib,json,os,platform,shutil,struct,subprocess,sys
from pathlib import Path
from mcct_boot4 import campaign as base
from mcct_boot4r4 import campaign as backend,reference as machine_ref
from mcct_boot4r5 import campaign as trust
from mcct_general2 import frontend as f,reference as ir,source_oracle as oracle
from mcct_general3 import direct
from mcct_e.proof import Z3
from . import lift,validate,portable
ROOT=Path(__file__).resolve().parents[1];FIX=ROOT/'fixtures/maturity5r1'
BOUND={'standing':'INFORMATION_ONLY','authority_effect':'NONE','g0':'CLOSED','live_effect_grants':0}
LANES=('gcc-O0','gcc-O2','clang-O0','clang-O2')
sha=base.sha;save=base.save;load=base.load;need=base.need

def blob(b):return {'bytes':len(b),'sha256':sha(b)}
def inventory(d):return {p.relative_to(d).as_posix():sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file() and p!=d/'SHA256SUMS'}
def seal(d):
    (d/'SHA256SUMS').write_text(''.join(h+'  '+n+'\n' for n,h in sorted(inventory(d).items())),encoding='ascii')
def run(args,raw=None,timeout=120):
    p=subprocess.run([str(x) for x in args],input=raw,capture_output=True,timeout=timeout,env={**os.environ,'LC_ALL':'C'})
    return p,{'argv':[str(x) for x in args],'returncode':p.returncode,'stdout_hex':p.stdout.hex(),'stderr_hex':p.stderr.hex()}

def wrapper(a):
    params=', '.join(['unsigned long long']*a) if a else 'void'
    args=', '.join(f'words[{i}]' for i in range(a))
    init=f'unsigned long long words[{a}] = {{0}};\n  for (unsigned i=0; i<{a}; ++i) for (unsigned j=0; j<8; ++j) {{ int c=getchar(); if(c==EOF) return 2; words[i] |= ((unsigned long long)c) << (8*j); }}\n  ' if a else ''
    return ('#include <stdio.h>\n#include <limits.h>\n_Static_assert(CHAR_BIT==8 && sizeof(unsigned long long)==8 && ULLONG_MAX==18446744073709551615ULL,"required ABI");\n'
            f'extern unsigned long long kernel({params});\nint main(void) {{\n  {init}if(getchar()!=EOF || ferror(stdin)) return 2;\n  unsigned long long result=kernel({args});\n  for(unsigned j=0;j<8;++j) if(putchar((int)((result>>(8*j))&255ULL))==EOF) return 3;\n  return fflush(stdout)==0 ? 0 : 3;\n}}\n').encode('ascii')

def source_refusals():
    rows=[]
    for n,src in sorted(load(FIX/'refusals.json').items()):
        try:lift.lift(src.encode('ascii'));raise RuntimeError('UNEXPECTED_LIFT:'+n)
        except lift.Outside as e:rows.append({'id':n,'source':blob(src.encode('ascii')),'status':'OUTSIDE_SUPPORTED_C_PROFILE','reason':str(e)})
    return rows

def proof_controls(z,ast,raw,a):
    rows=[]
    for name,replacement,inp in [('changed-value',b'(lshr p0 p1)',[3,1]),('erased-undefinedness',b'(shl p0 (band p1 (u64 63)))',[3,64])]:
        need(raw.count(b'(shl p0 p1)')==1,'PROOF_CONTROL_SOURCE');candidate=raw.replace(b'(shl p0 p1)',replacement);q=validate.query(ast,candidate,a);result=z.run(q).strip();need(result=='sat','CONTROL_NOT_SAT:'+name)
        c=validate.expected(ast,inp);h=oracle.execute(oracle.check_sources([candidate],lift.config(a)),struct.pack('<'+'Q'*a,*inp));need(c!=h and h['status']=='COMPUTED','CONTROL_NOT_REPRODUCED');rows.append({'id':name,'source_result':c,'candidate_result':h,'input':inp,'candidate':candidate.decode('ascii'),'query':q,'solver':result})
    return rows

def expected_h(c):return c if c['status']=='COMPUTED' else {'status':'REFUSED','reason':'SHIFT_RANGE'}

def summarize(programs,rows,refusals,controls,marshaling,portable_summary=None):
    return {'schema':'mcct.lift5.qualification.v1','status':'PASS_BOUNDED' if all(x['match'] for x in rows+marshaling) and all(x['solver']=='unsat' for x in programs.values()) else 'HELD','programs':len(programs),'unsat_translation_queries':sum(x['solver']=='unsat' for x in programs.values()),'cases':len(rows),'matching_cases':sum(x['match'] for x in rows),'defined_cases':sum(x['source']['status']=='COMPUTED' for x in rows),'undefined_cases':sum(x['source']['status']=='C_UNDEFINED_BEHAVIOR' for x in rows),'c_native_observations':sum(len(x['c_witnesses']) for x in rows),'hlir_native_observations':sum(len(x['native']) for x in rows),'hlir_interpreter_observations':sum(len(x['interpreters']) for x in rows),'source_profile_refusals':len(refusals),'sat_controls':len(controls),'marshaling_controls':len(marshaling),'native_fixed_points':3,'turn4_external_disposition':'HELD','turn5_scope':'PURE_UNSIGNED_C_SUBSET_LINUX_X86_64','portable_native_targets':'NOT_ESTABLISHED','conventional_portability_witnesses':portable_summary,'adversarial_campaign':False,**BOUND}

def identities(d,programs,rows,refusals,controls,marshaling,summary):
    sub={'manifest':blob((ROOT/'SHA256SUMS').read_bytes()),'programs':{k:{a:v[a] for a in ('source','hlir','arity','config','query','elf','historical_direct_elf')} for k,v in programs.items()},'roster':[{k:r[k] for k in ('program','inputs','source')} for r in rows],'refusals':refusals,'controls':[{k:v[k] for k in ('id','input','candidate','query')} for v in controls],**BOUND}
    sr=f.root('MCCT.LIFT5.SUBJECT.V1',sub)
    cor={'subject_root':sr,'programs':{k:{'solver':v['solver']} for k,v in programs.items()},'cases':rows,'marshaling':marshaling,'controls':[{k:v[k] for k in ('id','source_result','candidate_result','solver')} for v in controls],'summary':summary}
    cr=f.root('MCCT.LIFT5.CORRESPONDENCE.V1',cor)
    # C build paths, raw Clang AST pointer IDs, binaries and environment are occurrence data.
    occ={'correspondence_root':cr,'artifacts':{n:h for n,h in inventory(d).items() if n not in ('identity.json','SHA256SUMS','REVIEW-HANDOFF.md','unit-tests.log','git-revision.json','verification.json')}}
    return {'subject':sub,'subject_root':sr,'correspondence':cor,'correspondence_root':cr,'occurrence':occ,'occurrence_root':f.root('MCCT.LIFT5.OCCURRENCE.V1',occ)}

def qualify(d,zpath,authorized,with_portability=False):
    need(authorized,'FIXTURE_AUTHORIZATION_REQUIRED');need(sys.platform=='linux' and platform.machine()=='x86_64','LINUX_X86_64_REQUIRED');d=Path(d);d.mkdir(parents=True,exist_ok=False)
    sys.setrecursionlimit(10000);z=Z3(zpath);save(d/'environment.json',{**base.metadata(),'solver':z.identity,'python_executable':sys.executable,'target_abi':'CHAR_BIT=8, ULL=64, Linux x86-64',**BOUND})
    # No archived executable is run. Fresh direct seeds construct the native fixed point.
    backend.build_seed(d/'seed',False);p,log=run(['sh',ROOT/'tools/hlir-native-rebuild.sh','--authorize-fixture-execution',d/'seed',d/'native-compiler']);save(d/'reconstruct.json',log);need(p.returncode==0,'NATIVE_RECONSTRUCTION')
    for n,v in trust.spec()['expected_fixed_points'].items():need(blob((d/'native-compiler'/(n+'.elf')).read_bytes())==v,'FIXED_POINT:'+n)
    print('Three fresh native compiler fixed points match R005',file=sys.stderr,flush=True)
    roster=load(FIX/'roster.json');programs={};rows=[];marshaling=[];controls=[];refusals=source_refusals();save(d/'refusals.json',refusals)
    for n,inputs in sorted(roster.items()):
        pd=d/'programs'/n;pd.mkdir(parents=True);raw=(FIX/(n+'.c')).read_bytes();src=pd/'source.c';src.write_bytes(raw);hl,a=lift.lift(raw);cfg=lift.config(a);(pd/'lifted.hlir').write_bytes(hl);(pd/'wrapper.c').write_bytes(wrapper(a));save(pd/'config.json',cfg);save(pd/'decomposition.json',lift.decompose(raw))
        ast=validate.clang_ast(src);save(pd/'clang-ast.json',ast);q=validate.query(ast,hl,a);(pd/'divergence.smt2').write_text(q,encoding='ascii');result=z.run(q).strip();(pd/'solver.txt').write_text(result+'\n',encoding='ascii');need(result=='unsat','TRANSLATION_HELD:'+n+':'+result)
        ex,ret=trust.expect([hl],cfg);native=trust.compile_actual(d/'native-compiler',[hl],cfg,ex);pelf=pd/'entry.elf';backend.binary(pelf,native)
        image=f.link([f.compile_module(hl)],cfg);old=direct.write(image,pd/'historical-direct');orac=oracle.check_sources([hl],cfg);save(pd/'image.json',image)
        builds={}
        for lane in LANES:
            cc,opt=lane.split('-');p,log=run([cc,'-std=c11','-pedantic-errors','-Werror','-fno-builtin','-'+opt,src,pd/'wrapper.c','-o',pd/lane]);save(pd/(lane+'.build.json'),log);need(p.returncode==0,'C_BUILD:'+n+':'+lane);builds[lane]=blob((pd/lane).read_bytes())
        programs[n]={'source':blob(raw),'hlir':blob(hl),'arity':a,'config':cfg,'query':blob(q.encode('ascii')),'solver':result,'elf':blob(native),'historical_direct_elf':blob(old.read_bytes()),'conventional_artifacts':builds}
        save(d/'programs.json',programs)
        for inp in inputs:
            need(len(inp)==a and all(type(x) is int and 0<=x<=lift.MASK for x in inp),'FIXTURE_INPUT');b=struct.pack('<'+'Q'*a,*inp);c=validate.expected(ast,inp);target=expected_h(c)
            nv={'reconstructed_native':direct.run(pelf,b,'u64'),'historical_direct':direct.run(old,b,'u64')};iv={'independent_hlir_source':oracle.execute(orac,b),'checked_ir':ir.evaluate(image,b)};cv={}
            if c['status']=='COMPUTED':
                for lane in LANES:
                    p,log=run([pd/lane],b,30);cv[lane]={'status':'COMPUTED','value':int.from_bytes(p.stdout,'little')} if p.returncode==0 and not p.stderr and len(p.stdout)==8 else {'status':'ENVIRONMENT_FAILURE',**log}
            r={'program':n,'inputs':inp,'source':c,'target_expected':target,'native':nv,'interpreters':iv,'c_witnesses':cv,'c_execution':'DEFINED_INPUT_ONLY' if cv else 'SKIPPED_SOURCE_UNDEFINED','match':all(x==target for x in [*nv.values(),*iv.values()]) and all(x==c for x in cv.values())};rows.append(r)
            if not r['match']:save(d/'cases.json',rows);raise ValueError('WITNESS_DISAGREEMENT:'+n+':'+str(inp))
        # Boundary fixture: one byte short, one byte over. No conventional C execution.
        for b in ([b'\0'*(a*8-1)] if a else [])+[b'\0'*(a*8+1)]:
            expected={'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'} if len(b)>a*8 else {'status':'REFUSED','reason':'REQUIRE'}
            nv={'reconstructed_native':direct.run(pelf,b,'u64'),'historical_direct':direct.run(old,b,'u64')};iv={'independent_hlir_source':oracle.execute(orac,b),'checked_ir':ir.evaluate(image,b)};r={'program':n,'input_hex':b.hex(),'expected':expected,'native':nv,'interpreters':iv,'match':all(x==expected for x in [*nv.values(),*iv.values()])};marshaling.append(r);need(r['match'],'MARSHAL:'+n)
        if n=='left':controls=proof_controls(z,ast,hl,a)
        save(d/'cases.json',rows);save(d/'marshaling.json',marshaling);save(d/'proof-controls.json',controls)
        print(n+': UNSAT; '+str(len(inputs))+' case comparisons',file=sys.stderr,flush=True)
    ps=portable.qualify(d/'portability') if with_portability else None
    s=summarize(programs,rows,refusals,controls,marshaling,ps);save(d/'summary.json',s);save(d/'identity.json',identities(d,programs,rows,refusals,controls,marshaling,s));seal(d);return s

def verify(d,zpath):
    d=Path(d);expected={}
    for line in (d/'SHA256SUMS').read_text('ascii').splitlines():
        h,n=line.split('  ',1);need(n not in expected,'DUPLICATE_MANIFEST');expected[n]=h
    need(not any(p.is_symlink() for p in d.rglob('*')) and expected==inventory(d),'EVIDENCE_MANIFEST');z=Z3(zpath)
    programs=load(d/'programs.json');rows=load(d/'cases.json');marshaling=load(d/'marshaling.json');controls=load(d/'proof-controls.json');refusals=source_refusals();need(refusals==load(d/'refusals.json'),'REFUSAL_REPLAY')
    roster=load(FIX/'roster.json');need(set(roster)==set(programs),'PROGRAM_ROSTER');expected_rows=[];expected_m=[]
    for n,inputs in sorted(roster.items()):
        pd=d/'programs'/n;raw=(FIX/(n+'.c')).read_bytes();hl,a=lift.lift(raw);cfg=lift.config(a);pr=programs[n];need((pd/'source.c').read_bytes()==raw and (pd/'lifted.hlir').read_bytes()==hl and (pd/'wrapper.c').read_bytes()==wrapper(a) and load(pd/'config.json')==cfg,'SOURCE_REPLAY:'+n);need(f.canonical(load(pd/'decomposition.json'))==f.canonical(lift.decompose(raw)),'DECOMPOSITION_REPLAY')
        archived=load(pd/'clang-ast.json');ast=validate.clang_ast(pd/'source.c');q=validate.query(ast,hl,a);need(q==validate.query(archived,hl,a)==(pd/'divergence.smt2').read_text('ascii'),'QUERY_REPLAY:'+n);need(z.run(q).strip()==pr['solver']=='unsat' and (pd/'solver.txt').read_text('ascii')=='unsat\n','SOLVER_REPLAY:'+n)
        image=f.link([f.compile_module(hl)],cfg);need(load(pd/'image.json')==image,'IMAGE_REPLAY');elf,_=machine_ref.build(image);old=direct.build(image)[0];need((pd/'entry.elf').read_bytes()==elf and (pd/'historical-direct/entry.elf').read_bytes()==old,'ELF_REPLAY:'+n)
        need(pr=={'source':blob(raw),'hlir':blob(hl),'arity':a,'config':cfg,'query':blob(q.encode('ascii')),'solver':'unsat','elf':blob(elf),'historical_direct_elf':blob(old),'conventional_artifacts':{lane:blob((pd/lane).read_bytes()) for lane in LANES}},'PROGRAM_RECORD:'+n)
        op=oracle.check_sources([hl],cfg)
        for inp in inputs:
            c=validate.expected(ast,inp);t=expected_h(c);b=struct.pack('<'+'Q'*a,*inp);need(oracle.execute(op,b)==ir.evaluate(image,b)==t,'INTERPRETER_REPLAY');expected_rows.append({'program':n,'inputs':inp,'source':c,'target_expected':t,'native':{k:t for k in ('reconstructed_native','historical_direct')},'interpreters':{k:t for k in ('independent_hlir_source','checked_ir')},'c_witnesses':{k:c for k in LANES} if c['status']=='COMPUTED' else {},'c_execution':'DEFINED_INPUT_ONLY' if c['status']=='COMPUTED' else 'SKIPPED_SOURCE_UNDEFINED','match':True})
        for b in ([b'\0'*(a*8-1)] if a else [])+[b'\0'*(a*8+1)]:
            t={'status':'INPUT_REFUSED','reason':'INPUT_LIMIT'} if len(b)>a*8 else {'status':'REFUSED','reason':'REQUIRE'};need(oracle.execute(op,b)==ir.evaluate(image,b)==t,'MARSHAL_REPLAY');expected_m.append({'program':n,'input_hex':b.hex(),'expected':t,'native':{k:t for k in ('reconstructed_native','historical_direct')},'interpreters':{k:t for k in ('independent_hlir_source','checked_ir')},'match':True})
        if n=='left':need(controls==proof_controls(z,ast,hl,a),'SAT_CONTROL_REPLAY')
    need(rows==expected_rows and marshaling==expected_m,'CASE_REPLAY')
    for n,v in trust.spec()['expected_fixed_points'].items():need(blob((d/'native-compiler'/(n+'.elf')).read_bytes())==v,'FIXED_POINT_PIN')
    ps=portable.verify(d/'portability') if (d/'portability').is_dir() else None
    s=summarize(programs,rows,refusals,controls,marshaling,ps);need(s==load(d/'summary.json'),'SUMMARY');need(load(d/'identity.json')==identities(d,programs,rows,refusals,controls,marshaling,s),'IDENTITIES');return {'status':'PASS','manifest_entries':len(expected),'solver_queries_replayed':len(programs)+len(controls),'application_elf_rebuilds':len(programs)*2,'case_records_replayed':len(rows)+len(marshaling),'archived_execution':False,**BOUND}
