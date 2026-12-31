"""Rebuild native tools from reviewed HLIR and compare actual pinned source references."""
import hashlib,sys,platform,subprocess,struct,shutil,zipfile,json
from pathlib import Path
from mcct_common import ROOT,read,dump,sha,digest,need,env,file_identity
from mcct.model import root
from .api import source,pack_projection,decode_result,NAMES,STATUS
from .fixtures import raw_hash_cases,vm_cases,OPS
from .sources import bind_sources,inventory,hash_preimages
from .governance import compile_contracts
from ..selfhost3.api import seed
from ..selfhost.model import parse
from ..selfhost2.trace import reference_trace
from ..selfhost2.campaign import putexe,disassemble
from ..selfhost.campaign import native_run,verify_elf

def hashes(body):return hashlib.sha256(body).digest()
def envelope_controls(b):
    # Ordinary integrity/format controls, not a fuzzing or adversarial campaign.
    def rebind(v):return hashes(v)+v
    yield 'outer_digest_mismatch',bytes(32)+b,'NATIVE_PROGRAM_ROOT_MISMATCH'
    # Rebind outer digest only; internal commitments remain as emitted originally.
    beg=b.index(b'BEGIN\n')+6;end=b.index(b'END\t',beg)
    changed=b[:beg]+b[beg:end].replace(b'PUSH\t1\n',b'PUSH\t2\n',1)+b[end:]
    need(changed!=b,'CONTROL_CHANGE')
    yield 'code_digest_mismatch',rebind(changed),'NATIVE_CODE_DIGEST_MISMATCH'
    yield 'body_digest_mismatch',rebind(b.replace(b'PROGRAM\tboundary\n',b'PROGRAM\tboundaryx\n',1)),'NATIVE_BODY_DIGEST_MISMATCH'
    yield 'truncated_trailer',rebind(b[:end]),'NATIVE_DENOMINATOR_MISMATCH'
    yield 'trailing_bytes',rebind(b+b'\n'),'NATIVE_TRAILING_DATA_REFUSED'
    yield 'wrong_header',rebind(b.replace(b'\tI64\n',b'\tI32\n',1)),'NATIVE_PROGRAM_HEADER_INVALID'
    yield 'noncanonical_integer',rebind(b.replace(b'PUSH\t1\n',b'PUSH\t01\n',1)),'NATIVE_INSTRUCTION_INVALID'
    yield 'bad_opcode',rebind(b.replace(b'PUSH\t1\n',b'NOPE\t1\n',1)),'NATIVE_INSTRUCTION_INVALID'
    yield 'count_mismatch',rebind(b.replace(b'END\t2\t',b'END\t3\t',1)),'NATIVE_DENOMINATOR_MISMATCH'

def campaign(private,parent_history,work,out):
    work=Path(work).resolve();out=Path(out).resolve();need(ROOT not in work.parents and ROOT not in out.parents and ROOT not in (work,out),'OUTPUT_OUTSIDE_SOURCE');need(sys.platform=='linux' and platform.machine()=='x86_64','NATIVE_HOST');work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
    pins={x['file']:x['sha256'] for x in read(ROOT/'spec/history-lock.json')};need(sha(parent_history)==pins['MCCT-0.8.0a1-EVIDENCE-AND-HISTORY.zip'],'PARENT_HISTORY_PIN')
    tools={n:shutil.which(n) for n in ('gcc','clang','objdump')};need(all(tools.values()),'C_WITNESSES_REQUIRED');dump(out/'tools.json',{**{n:file_identity(p) for n,p in tools.items()},'python':file_identity(sys.executable),'native_PATH':'/nonexistent'})
    deps,bindings=bind_sources(private,work/'deps');dump(out/'dependencies.json',bindings);inv=inventory(deps);dump(out/'source-inventory.json',inv)
    from ucm.native_core import build_native_program,lower_native_program,execute_native_reference,native_core_profile,compile_native_core
    from uclop.canonical import Refusal
    from uclsh.canonical import sha256_bytes
    dump(out/'ucm-native-profile.json',native_core_profile())
    boot=out/'bootstrap';boot.mkdir();s=seed('compact');(boot/'compiler.hlir').write_bytes(s['source']);p=putexe(boot/'seed.elf',s['elf']);ncall=0
    def call(p,b):
        nonlocal ncall
        ncall+=1;return native_run(p,b)
    r=call(p,s['source']);need(r[0]==0,'BOOTSTRAP_SEED');g2=putexe(boot/'stage2.elf',r[1]);r2=call(g2,s['source']);need(r2==r,'BOOTSTRAP_FIXED');g3=putexe(boot/'stage3.elf',r2[1]);prefix='MCCT-0.8.0a1-EVIDENCE-HISTORY/sh3/clean-out/bootstrap/compact/'
    with zipfile.ZipFile(parent_history) as z:need(z.read(prefix+'stage2.elf')==r[1],'PARENT_FIXED_POINT')
    bootrow={'source_sha256':digest(s['source']),'seed_sha256':sha(p),'stage2_sha256':sha(g2),'stage3_sha256':sha(g3),'exact_parent':True,'fixed_bytes':g2.stat().st_size};dump(out/'bootstrap.json',bootrow)
    components=[];native={}
    for name in NAMES:
        raw=source(name);d=out/name;d.mkdir();(d/'source.hlir').write_bytes(raw);r1=call(g2,raw);r2=call(g3,raw);need(r1[0]==0 and r1==r2,'NATIVE_EMISSION_DRIFT');a=putexe(d/'entry.elf',r1[1]);native[name]=a;code=r1[1][4096:];(d/'entry.text.bin').write_bytes(code);dump(d/'elf-check.json',verify_elf(r1[1],code));trace=reference_trace(raw);need(call(g2,b'(inspect '+raw+b')')==(0,trace),'TYPED_TRACE');(d/'typed.bin').write_bytes(trace);dec=disassemble(tools['objdump'],code,d);ps=parse(raw);components.append({'name':name,'source_sha256':digest(raw),'typed_sha256':digest(trace),'local_ir_root':ps['ir_root'],'elf_sha256':sha(a),'bytes':a.stat().st_size,'code_sha256':digest(code),'decoded_instruction_records':dec,'native_generations_equal':2})
    dump(out/'components.json',components)
    # Exact pinned C17 VM, independently compiled with GCC and Clang.
    cd=out/'c-witnesses';cd.mkdir();csrc=deps['UCM']/'native/ucm_native_core.c';(cd/'ucm_native_core.c').write_bytes(csrc.read_bytes());cpaths={}
    for n in ('gcc','clang'):
        exe=cd/(n+'.elf');compiler={'available':True,'name':n,'path':tools[n],'version':subprocess.run([tools[n],'--version'],capture_output=True,text=True,check=True).stdout.splitlines()[0]};rr=compile_native_core(source=csrc,output=exe,compiler=compiler);dump(cd/(n+'.build.json'),rr);cpaths[n]=exe
    hashes_rows=[]
    for name,profile,b,expected in [(n,'RAW_BYTES',b,sha256_bytes(b)) for n,b in raw_hash_cases()]+list(hash_preimages()):
        need(digest(b)==expected,'REFERENCE_HASH');st,v=call(native['sha256'],b);need(st==0 and v.hex()==expected,'NATIVE_SHA:'+name);hashes_rows.append({'name':name,'profile':profile,'preimage_hex':b.hex(),'preimage_bytes':len(b),'expected_sha256':expected,'native_sha256':v.hex(),'exit_status':st})
    st,v=call(native['sha256'],b'x'*131073);need((st,v)==(2,b''),'HASH_INPUT_LIMIT');dump(out/'hash-cases.json',hashes_rows);dump(out/'hash-limit.json',{'input_bytes':131073,'status':st,'output_hex':v.hex()})
    # Distinct canonical encodings of the same Unicode-bearing subject stay distinct.
    hg={r['name']:r for r in hashes_rows};need(hg['CGRE_4']['native_sha256']!=hg['UCL_SH_4']['native_sha256'],'ASCII_UTF8_DISTINCTION');need(hg['UGK_mcct.fixture.v1_4']['native_sha256']!=hg['UGK_mcct.alternate.v1_4']['native_sha256'],'DOMAIN_SEPARATION')
    tmp=work/'program.ucln';vmrows=[];c_calls=0
    def c_run(exe,raw,expected):
        nonlocal c_calls
        tmp.write_bytes(raw);c_calls+=1;q=subprocess.run([str(exe),str(tmp),expected],capture_output=True,env={**env(),'PATH':'/nonexistent'},timeout=15)
        return {'status':q.returncode,'stdout_hex':q.stdout.hex(),'stderr':q.stderr.decode('utf8',errors='strict')}
    for c in vm_cases():
        p=build_native_program(program_id=c['name'],registers=c['registers'],max_steps=c['max_steps'],instructions=c['instructions'],expected_result_i64=c['expected_result_i64']);raw=lower_native_program(p);h=digest(raw)
        try:ref=execute_native_reference(p)
        except Refusal as e:ref={'status':'REFUSED','reason':e.code}
        if c['expected_refusal'] is None:expected={'program_sha256':h,'result_i64':c['expected_result_i64'],'status':'PASS','steps':c['expected_steps']}
        else:expected={'status':'REFUSED','reason':c['expected_refusal']}
        need(ref==expected,'PYTHON_REFERENCE:'+c['name']);ns,nb=call(native['ucl_native_i64'],pack_projection(raw,h));need(ns==0,'VM_NATIVE_EXIT:'+c['name']);nr=decode_result(nb,h,c['expected_result_i64'] if c['expected_refusal'] is None else None);nr.pop('authority_effect',None);need(nr==expected,'VM_NATIVE_DIVERGENCE:'+c['name']);c_ob={}
        for n,exe in cpaths.items():
            ob=c_run(exe,raw,h);c_ob[n]=ob
            if expected['status']=='PASS':need(ob['status']==0 and json.loads(bytes.fromhex(ob['stdout_hex']))==expected and not ob['stderr'],'C_NATIVE_DIVERGENCE:'+c['name']+':'+n)
            else:need(ob['status']==3 and ob['stdout_hex']=='' and ob['stderr'].strip()==expected['reason'],'C_NATIVE_REFUSAL:'+c['name']+':'+n)
        vmrows.append({'case':c['name'],'program':p,'projection_hex':raw.hex(),'projection_sha256':h,'expected':expected,'python':ref,'native_exit':ns,'native_output_hex':nb.hex(),'native':nr,'c':c_ob})
    dump(out/'vm-cases.json',vmrows)
    # Exact I64 authoring and wire distinction: expected_result_i64 is absent from
    # upstream projection. Consumer must compare this bound caller obligation.
    p=build_native_program(program_id='boundary',registers=[],max_steps=2,instructions=[{'op':'PUSH','arg':1},{'op':'HALT'}],expected_result_i64=1);raw=lower_native_program(p);controls=[]
    for name,b,reason in envelope_controls(raw):
        st,v=call(native['ucl_native_i64'],b);need(st!=0 and not v,'ENVELOPE_REFUSAL:'+name);cs={n:c_run(exe,b[32:],b[:32].hex()) for n,exe in cpaths.items()};need(all(x['status']==3 and x['stdout_hex']=='' and x['stderr'].strip()==reason for x in cs.values()),'C_ENVELOPE:'+name);controls.append({'name':name,'input_hex':b.hex(),'native_status':st,'native_output_hex':v.hex(),'c_expected_reason':reason,'c':cs})
    dump(out/'envelope-controls.json',controls)
    p2=build_native_program(program_id='boundary',registers=[],max_steps=2,instructions=p['instructions'],expected_result_i64=2);need(lower_native_program(p2)==raw and p['program_root']!=p2['program_root'],'EXPECTED_METADATA_DISTINCTION');st,v=call(native['ucl_native_i64'],pack_projection(raw,digest(raw)));need(st==0,'EXPECTED_METADATA_NATIVE');
    try:decode_result(v,digest(raw),2);raise AssertionError('expected result mismatch accepted')
    except ValueError as e:need('NATIVE_EXPECTED_RESULT_MISMATCH' in str(e),'EXPECTED_RECEIVER_MISMATCH')
    try:execute_native_reference(p2);raise AssertionError('upstream expected mismatch accepted')
    except Refusal as e:need(e.code=='NATIVE_EXPECTED_RESULT_MISMATCH','EXPECTED_REF_MISMATCH')
    dump(out/'expected-metadata-boundary.json',{'source_roots':[p['program_root'],p2['program_root']],'wire_sha256':digest(raw),'wire_equal':True,'native_exit':st,'native_output_hex':v.hex(),'receiver_disposition':'NATIVE_EXPECTED_RESULT_MISMATCH','reference_disposition':'NATIVE_EXPECTED_RESULT_MISMATCH','authority_effect':'NONE'})
    # Actual MCRM sees the serialized outcome transcript, not an equivalence claim.
    from mcct_i.mcrm_bridge import actual_stdout,text
    cm=[]
    for name,e,a in [('sha256',[r['expected_sha256'] for r in hashes_rows],[r['native_sha256'] for r in hashes_rows]),('ucl_native_i64',[r['expected'] for r in vmrows],[r['native'] for r in vmrows])]:
        x=actual_stdout(e,text(a),0,'NATIVE_SUBSTRATE_SERIALIZED_OUTCOME_ADAPTER');need(x['verdict']['mcrm']=='behavior_match','MCRM');cm.append({'component':name,'comparison':x})
    dump(out/'mcrm.json',cm)
    g=compile_contracts([*components,{'source_inventory_root':root(inv),'dependency_bindings':bindings}]);dump(out/'governance.json',g)
    from jnana_mcir_admission_readiness import evaluate as ready
    from jnana_local_mcir_admission_court import gap_certificate
    ev={'source_or_executable_realization':True,'compile_receipt':True,'run_receipt':False,'mcrm_behavior_match':True,'bridge_bundle':False,'bounded_goorrt_local_validation':False,'standing_preserving_court_handoff':False,'tier4_tier5_witness_ingested':False,'stage_l_authority_present_and_verified':False,'nonclaim_ledger':True,'refusal_path':True}
    rv=ready(ev);need(not rv['admission_ready'] and not rv['mcir_admission_granted'],'MCIR_ADMISSION');dump(out/'mcir-hold.json',{'inputs':ev,'result':rv,'gap':gap_certificate('MCCT.SUBSTRATE.I64','Full canonical MCIR/CEIR compiler closure, qualified witness bridge and external admission unavailable'),'authority_effect':'NONE'})
    summary={'schema':'mosaic.mcct.substrate1.summary.v1','standing':'INFORMATION_ONLY','authority_effect':'NONE','bootstrap':bootrow,'components':components,'source_surfaces':len(inv['surfaces']),'source_bindings':len(bindings),'hash_cases':len(hashes_rows),'raw_hash_cases':sum(r['profile']=='RAW_BYTES' for r in hashes_rows),'cross_subsystem_hash_cases':sum(r['profile']!='RAW_BYTES' for r in hashes_rows),'vm_programs':len(vmrows),'vm_successes':sum(r['expected']['status']=='PASS' for r in vmrows),'vm_refusals':sum(r['expected']['status']=='REFUSED' for r in vmrows),'opcodes_exercised':sorted({i['op'] for r in vmrows for i in r['program']['instructions']}),'native_vm_comparisons':len(vmrows),'c_vm_comparisons':len(vmrows)*2,'python_vm_comparisons':len(vmrows),'envelope_controls':len(controls),'expected_metadata_control':True,'native_process_calls':ncall,'c_process_calls':c_calls,'amcas_requirements':g['requirement_count'],'amcas_obligations':len(g['amcas_ir']['obligations']),'rsc_configurations':len(g['configurations']),'rsc_refusal_controls':len(g['refusal_controls']),'mcrm_matches':len(cm),'hash_root':root(hashes_rows),'vm_root':root(vmrows),'envelope_root':root(controls),'source_inventory_root':root(inv),'parent_amcas_root':g['parent_amcas_ir_root'],'mcir_ceir':'HELD','nonclaims':['NO_CANONICALIZATION_MIGRATION','NO_UNIVERSAL_VM_PROOF','NO_FULL_UCL_SH','NO_FULL_SUBSTRATE_SELFHOST','NO_MCIR_CEIR_ADMISSION','NO_LIVE_UGK','NO_INDEPENDENT_ADMISSION','NO_PUBLICATION']}
    need(set(summary['opcodes_exercised'])==set(OPS),'OPCODE_DENOMINATOR');dump(out/'summary.json',summary);return summary
