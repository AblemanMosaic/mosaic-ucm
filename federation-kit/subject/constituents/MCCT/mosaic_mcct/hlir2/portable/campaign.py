"""Replayable local migration study, not activation or replacement admission."""
import collections,json,random,re,shutil,subprocess,sys,tarfile,zipfile,struct
from pathlib import Path
from mcct_common import ROOT,sha,digest,dump,read,need,env,file_identity
from mcct.model import root
from mcct_c.elf import inspect
from mcct_c.observe import parse_symbols
from mcct_i.mcrm_bridge import compare
from ..native.machine import flatten,outcome,SENTINEL
from .host import range_checks
from ..native.lower import compile_hlir2,PROFILES
from ..model import evaluate,composition,parse
from ..fixtures import cases,oracle
from ...dependencies import bind
from .lower import compile_portable,TARGETS
from .arm_machine import ArmMachine
from .application import build_upper,SOURCE,LIMIT
from .governance import compile_contracts
K34_PIN='665f53321a2d6d4b90bf758f02d72fc1761dcfa62fd8f46cde0f093de9f0ac41'
PREFIX='CGSOS/Constitutive_Foundation/'

def run(cmd,cwd,inp=None):
 r=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env(),input=inp,capture_output=True,timeout=45);need(r.returncode==0,'PROCESS:'+str(cmd)+' '+r.stderr.decode(errors='replace'));return r.stdout

def external(d,q,target,tools):
 p=d/'entry.o';code=q['code'];s=run([tools['readelf'],'-sW',p.name],d).decode();(d/'symbols.txt').write_text(s);sy,und=parse_symbols(s);need(not und and set(sy)=={'mcct_entry'},'SYMBOLS');rs=inspect(p,sy)['regions']['mcct_entry'];need(p.read_bytes()[rs['file_offset']:rs['file_offset']+rs['size_bytes']]==code and not rs['section_relocation_tables'],'REGION')
 ds=run([tools['llvm-objdump'],'-d','-M','no-aliases',p.name],d).decode() if target=='aarch64_aapcs64' else run([tools['llvm-objdump'],'-d',p.name],d).decode();(d/'disassembly.txt').write_text(ds);offset=0;rows=[]
 for line in ds.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s+(.*)$',line)
  if not m:continue
  a=int(m[1],16);v=m[2].strip();need(a==offset,'DECODE_OFFSET');parts=v.split()
  if target=='aarch64_aapcs64':
   need(re.fullmatch('[0-9a-f]{8}',parts[0]) is not None,'ARM_RAW_WORD');b=int(parts[0],16).to_bytes(4,'little');asm=' '.join(parts[1:]).split('//')[0].strip()
  else:
   raw=[]
   while parts and re.fullmatch('[0-9a-f]{2}',parts[0]):raw.append(int(parts.pop(0),16))
   b=bytes(raw);asm=' '.join(parts)
  need(b and asm and not any(x in asm for x in ('<unknown>','(bad)','.word','.byte')) and code[a:a+len(b)]==b,'EXTERNAL_DECODE');rows.append((a,asm));offset+=len(b)
 need(offset==len(code),'DECODE_COVERAGE');run([tools['ld.lld'],'-m','aarch64linux' if target=='aarch64_aapcs64' else 'elf_x86_64','-r',p.name,'-o','linked.o'],d);ls=run([tools['readelf'],'-sW','linked.o'],d).decode();sy,und=parse_symbols(ls);lr=inspect(d/'linked.o',sy)['regions']['mcct_entry'];need(not und and (d/'linked.o').read_bytes()[lr['file_offset']:lr['file_offset']+lr['size_bytes']]==code and not lr['section_relocation_tables'],'LINK_REGION');reasm=None
 if target=='aarch64_aapcs64':
  lines=['.text','.global mcct_entry','.type mcct_entry, %function','mcct_entry:']
  for at,asm in rows:
   m=re.search(r'0x([0-9a-f]+) <[^>]+>$',asm)
   if m:asm=asm[:m.start()]+'.L'+m[1]
   lines.extend(['.L'+format(at,'x')+':',asm])
  lines.append('.size mcct_entry, .-mcct_entry');(d/'witness.s').write_text('\n'.join(lines)+'\n');run([tools['clang'],'--target=aarch64-unknown-linux-gnu','-c','witness.s','-o','reassembled.o'],d);ss=run([tools['readelf'],'-sW','reassembled.o'],d).decode();sy,und=parse_symbols(ss);ar=inspect(d/'reassembled.o',sy)['regions']['mcct_entry'];need(not und and not ar['section_relocation_tables'],'ASSEMBLER_CLOSURE');reasm=(d/'reassembled.o').read_bytes()[ar['file_offset']:ar['file_offset']+ar['size_bytes']]==code
  # Alias encodings can differ, so exact reassembly is separately reported.
 return {'instructions':len(rows),'decoded_bytes':offset,'region_sha256':digest(code),'object_sha256':sha(p),'linked_sha256':sha(d/'linked.o'),'external_link_region_exact':True,'external_arm_reassembly_exact':reasm}

def upper_inputs():
 r=random.Random('mcct-turn3-byte-v1');return [{'buf':list(range(i,i+8))} for i in range(0,256,8)]+[{'buf':[r.randrange(256) for _ in range(8)]} for _ in range(64)]

def extract_k34(archive,d):
 need(sha(archive)==K34_PIN,'K34_PIN');d.mkdir();members={'source.c':'imports/Jnana/K34/source/normalize_upper.c','old.bin':'imports/Jnana/K34/realization/normalize_upper_gcc.bin','historic-input.bin':'imports/Jnana/K34/fixtures/input.txt','historic-expected.bin':'imports/Jnana/K34/fixtures/expected_output.txt','component.json':'registry/K34_CSL_COMPONENT_ENTRY.json','postcondition.json':'registry/K34_POSTCONDITION_SPECIFICATION.json','admission.json':'evidence/K34_REALIZATION_ADMISSION_RECORD.json','compiler.json':'registry/K34_COMPILER_PROFILE.json','binary.json':'registry/K34_BINARY_REALIZATION_RECORD.json'}
 with tarfile.open(archive,'r:gz') as z:
  for n,path in members.items():
   m=z.getmember(PREFIX+path);need(m.isfile() and m.size<2**20,'K34_MEMBER');(d/n).write_bytes(z.extractfile(m).read())
 post=read(d/'postcondition.json');need((d/'historic-input.bin').read_bytes().upper()==(d/'historic-expected.bin').read_bytes(),'K34_POSTCONDITION_BYTES');need(sha(d/'source.c')=='c581db2220cc17e9e28feb739c896d1448a2bde625c6ddf51386b69d334190cf','K34_SOURCE');need(sha(d/'historic-input.bin')==post['input_sha256'] and sha(d/'historic-expected.bin')==post['expected_output_sha256'],'K34_FIXTURE');need(sha(d/'old.bin')=='6c7d3df3352dc67ca095ab109eca7de6beffecc6c7e697200f86ae02324365fe','K34_BINARY');return {n:{'path':PREFIX+p,'sha256':sha(d/n)} for n,p in members.items()}

def migration(k34,d,tools):
 src=d/'historical';ids=extract_k34(k34,src);p=build_upper();(d/'upper.elf').write_bytes(p['elf']);(d/'upper.elf').chmod(0o700);(d/'upper.text.bin').write_bytes(p['code']);dump(d/'app-receipt.json',p['receipt']);(d/'app-elf.txt').write_bytes(run([tools['readelf'],'-h','-l','upper.elf'],d));# Fresh source compilation, not execution of historic binary.
 for c in ('gcc','clang'):run([tools[c],'-O2','historical/source.c','-o',c+'-reference'],d)
 profile=read(src/'compiler.json');run([tools['gcc'],*profile['flags'],'historical/source.c','-o','historic-profile-rebuild'],d);historic_equal=sha(d/'historic-profile-rebuild')==sha(src/'old.bin')
 run([tools['clang'],'-O0','-S','-emit-llvm','historical/source.c','-o','source.ll'],d)
 (d/'historical-symbols.txt').write_bytes(run([tools['readelf'],'-Ws','historical/old.bin'],d));(d/'reference-symbols.txt').write_bytes(run([tools['readelf'],'-Ws','gcc-reference'],d))
 ll=(d/'source.ll').read_text();calls=sorted(set(re.findall(r'\bcall\b[^\n]*?@([A-Za-z_][A-Za-z0-9_]*)\(',ll)));need(set(['fopen','fgetc','toupper','fputc','fclose'])<=set(calls),'SOURCE_IR_CALLS')
 dump(d/'decomposition.json',{'source_sha256':ids['source.c']['sha256'],'llvm_sha256':sha(d/'source.ll'),'observed_ir_callees':calls,'semantic_core':'toupper over C-locale byte input','effect_boundary':'fopen/fgetc/fputc/fclose and argv; original file API remains distinct','inferred_intent':'bounded candidate only; K34 postcondition independently declared','historic_profile_rebuild_sha256':sha(d/'historic-profile-rebuild'),'historic_binary_sha256':sha(src/'old.bin'),'historic_compiler_hash_matches':sha(Path(tools['gcc']).resolve())==profile['compiler_sha256'],'historic_profile_rebuild_exact':historic_equal,'authority_effect':'NONE'})
 r=random.Random('mcct-turn3-stream-v1');vs=[(src/'historic-input.bin').read_bytes(),b'',bytes(range(256)),b'aZ0\x00\xff\n',b'a'*4096,b'Z'*4097]+[bytes(r.randrange(256) for _ in range(n)) for n in [1,2,7,8,9,15,16,17,31,32,33,63,64,65,127,255,256,257,1023,2048,4095,4096,4097,4200]]
 rec=[];native=legacy=0
 for i,b in enumerate(vs):
  exp=b.upper();valid=len(b)<=LIMIT;rr=subprocess.run([str(d/'upper.elf')],input=b,capture_output=True,timeout=10,env=env(),cwd=d);need((rr.returncode,rr.stdout,rr.stderr)==((0,exp,b'') if valid else (2,b'',b'')),'UPPER_APP_OUTCOME');native+=1;row={'input_hex':b.hex(),'expected_output_hex':exp.hex() if valid else '', 'status':rr.returncode,'stdout_hex':rr.stdout.hex(),'legacy':{}}
  if valid:
   (d/'input.bin').write_bytes(b)
   for c,exe in [('gcc','gcc-reference'),('clang','clang-reference'),('historic_profile','historic-profile-rebuild')]:
    out=d/'legacy-output.bin';out.unlink(missing_ok=True);run([d/exe,'input.bin','legacy-output.bin'],d);v=out.read_bytes();need(v==exp==rr.stdout,'LEGACY_OUTPUT');row['legacy'][c]=v.hex();legacy+=1
  rec.append(row)
 (d/'input.bin').unlink(missing_ok=True);(d/'legacy-output.bin').unlink(missing_ok=True);dump(d/'stream-results.json',rec);cmp=compare([{'status':x['status'],'stdout_hex':x['expected_output_hex']} for x in rec],[{'status':x['status'],'stdout_hex':x['stdout_hex']} for x in rec]);need(cmp['verdict']['mcrm']=='behavior_match','MCRM_STREAM');dump(d/'mcrm.json',cmp)
 # Legacy pure byte semantics versus newly bounded stream effect envelope, not file ABI equivalence.
 candidate={'schema':'mosaic.mcct.cgsos.k34.realization-proposal.v1','semantic_identity':read(src/'component.json')['semantic_identity'],'historic_component_root':read(src/'component.json')['component_root'],'historic_realization':read(src/'admission.json')['realization_id'],'historic_archive_sha256':K34_PIN,'source_members':ids,'proposed_elf_sha256':p['receipt']['elf_sha256'],'new_hlir_root':p['receipt']['semantic_root'],'correspondence':'ASCII_BYTE_TRANSFORM_C_LOCALE_BOUNDED','runtime_envelope':'LINUX_STDIN_STDOUT_4096_BYTE_LIMIT_NOT_ORIGINAL_FILE_ABI','rollback':'RETAIN_ORIGINAL_GCC_R1','active_assembly_membership':False,'ambient_execution_reachability':False,'authority_effect':'NONE','standing':'INFORMATION_ONLY','replaceability':'HELD_D8_NOT_ESTABLISHED','live_ugk_grant':'HELD'};dump(d/'migration-proposal.json',candidate)
 return {'cases':len(rec),'actual_native_processes':native,'legacy_processes':legacy,'expected_budget_refusals':sum(x['status']==2 for x in rec),'exact_historical_fixture':True,'elf_sha256':p['receipt']['elf_sha256'],'elf_bytes':len(p['elf']),'code_bytes':p['receipt']['kernel_size'],'candidate_root':root(candidate),'legacy_compilers':{c:sha(d/(c+'-reference')) for c in ('gcc','clang')},'historic_profile_rebuild_exact':historic_equal,'historic_profile_rebuild_sha256':sha(d/'historic-profile-rebuild'),'source_llvm_sha256':sha(d/'source.ll')}

def campaign(private,parent_history,k34,work,out):
 work=Path(work).resolve();out=Path(out).resolve();need(not work.exists() and not out.exists() and work!=ROOT and out!=ROOT and ROOT not in work.parents and ROOT not in out.parents,'NEW_EXTERNAL_DIRS');work.mkdir(parents=True);out.mkdir(parents=True);pin=next(r for r in read(ROOT/'spec/history-lock.json') if r['file']=='MCCT-0.3.0a1-EVIDENCE-AND-HISTORY.zip');need(sha(parent_history)==pin['sha256'],'PARENT_PIN');deps,recs=bind(private,work/'deps',('UCM','JNANA_STAGE_D'));dump(out/'dependency.json',recs);tools={k:shutil.which(k) for k in ('gcc','clang','llvm-objdump','readelf','ld.lld')};need(all(tools.values()),'WITNESS_TOOLS');dump(out/'tools.json',{k:file_identity(v) for k,v in tools.items()});counts=collections.Counter();rows=[];hist='MCCT-0.3.0a1-EVIDENCE-HISTORY/turn2/clean-out/'
 with zipfile.ZipFile(parent_history) as z:
  for p in sorted((ROOT/'fixtures/hlir2').glob('*.hlir'))+[SOURCE]:
   name=p.stem;raw=p.read_bytes();d=out/name;d.mkdir();is_upper=p==SOURCE;vs=upper_inputs() if is_upper else cases(name);ex=[{'status':'OK','value':list(bytes(v['buf']).upper())} if is_upper else oracle(name,v) for v in vs];need(all(evaluate(raw,v)==e for v,e in zip(vs,ex)),'REFERENCE_ORACLE');dump(d/'inputs.json',vs);dump(d/'expected.json',ex);row={'module':name,'ir_root':parse(raw)['ir_root'],'targets':{}};counts['cases']+=len(vs);old=[]
   if is_upper:
    from ..ucl import compile_bound,run_bound
    from uclsh.vm import Machine as UCLMachine
    from uclsh.canonical import canonical_bytes
    from ..governance import compile_obligations
    u,a=compile_bound(raw,deps['UCM']);(d/'module.ucl.json').write_bytes(u);(d/'compiled.ucl.json').write_bytes(canonical_bytes(a));vm=UCLMachine(a);uv=[run_bound(raw,v,vm) for v in vs];need(uv==ex,'UPPER_UCL');dump(d/'ucl-outcomes.json',uv);dump(d/'composition-obligations.json',compile_obligations(raw));counts['ucl_upper_calls']=len(uv);counts['ucl_compiler_agreements']=1
   if not is_upper:
    for t in PROFILES:
     q=compile_hlir2(raw,t);base=hist+name+'/'+t+'/';need(q['object']==z.read(base+'entry.o') and q['code']==z.read(base+'entry.text.bin'),'PARENT_STRUCTURED_PARITY');counts['parent_direct_regions']+=1;old.append(json.loads(z.read(base+'execution.json')))
   for target in TARGETS:
    f=d/target;f.mkdir();q=compile_portable(raw,target);a=q['abi'];dump(f/'abi.json',a);dump(f/'receipt.json',q['receipt']);dump(f/'execution-ir.json',q['execution_ir']);(f/'entry.o').write_bytes(q['object']);(f/'entry.text.bin').write_bytes(q['code']);w=external(f,q,target,tools);dump(f/'external.json',w);counts['external_instructions']+=w['instructions'];counts['link_regions']+=1
    if target=='x86_64_sysv':
     run([sys.executable,'-B',ROOT/'tools/portable-host-worker.py',p,d/'inputs.json',f/'host.json'],f);h=read(f/'host.json');need(h['code_sha256']==q['receipt']['code_sha256'],'HOST_CODE_PIN');obs=h['observations'];controls=h['abi_controls'];range_controls=h['range_controls'];counts['native_calls']+=len(obs)
    else:
     m=ArmMachine(q['code'],q['receipt']['stack_bytes']);obs=[m.run(flatten(a,v),a['input_words'],a['output_words']) for v in vs];flat=flatten(a,vs[0]);controls=[m.run(flat,len(flat),a['output_words'],input_length=len(flat)+1),m.run(flat,len(flat),a['output_words'],output_length=a['output_words']+1)];range_controls=range_checks(a,flat,m);counts['arm_model_calls']+=len(obs);counts['arm_steps']+=sum(r['steps'] for r in obs);counts['arm_reassembly_exact']+=int(w['external_arm_reassembly_exact'])
    need(len(obs)==len(ex) and all(outcome(a,r['status_code'],r['words'])==e for r,e in zip(obs,ex)),'PORTABLE_DIVERGENCE');need(all(r['status_code']==a['status_codes']['ABI_LENGTH'] and r['words']==[SENTINEL]*a['output_words'] for r in controls),'ABI_CONTROLS');counts['abi_controls']+=2;need(all(r['status_code']==a['status_codes']['INPUT_TYPE_OR_RANGE'] and r['words']==[SENTINEL]*a['output_words'] for r in range_controls),'ABI_RANGE_CONTROLS');counts['range_controls']+=len(range_controls);dump(f/'range-controls.json',range_controls)
    for i,r in enumerate(obs):need(all((r['status_code'],r['words'])==(lane[i]['status_code'],lane[i]['words']) for lane in old),'HISTORICAL_OUTCOME_DIVERGENCE');counts['historical_comparisons']+=len(old)
    dump(f/'observations.json',obs);dump(f/'abi-controls.json',controls);cmp=compare(ex,[outcome(a,r['status_code'],r['words']) for r in obs]);need(cmp['verdict']['mcrm']=='behavior_match','MCRM');dump(f/'mcrm.json',cmp);counts['mcrm_lanes']+=1;row['targets'][target]={'object_sha256':q['receipt']['object_sha256'],'code_sha256':q['receipt']['code_sha256'],'code_bytes':len(q['code']),'cases':len(obs),'execution':'ACTUAL_NATIVE_X86_64' if target=='x86_64_sysv' else 'LOCAL_ARM_BYTE_MODEL','transcript_root':root(obs),'external':w}
   rows.append(row);print(name,len(vs),flush=True)
 d=out/'migration';d.mkdir();mig=migration(k34,d,tools);g=compile_contracts(rows);dump(out/'governance.json',g);summary={'schema':'mosaic.mcct.turn3.summary.v1','standing':'INFORMATION_ONLY','authority_effect':'NONE','counts':dict(counts),'modules':rows,'migration':mig,'new_amcas_requirements':g['requirement_count'],'new_amcas_obligations':len(g['amcas_ir']['obligations']),'rsc_configuration_pass':len(g['configurations']),'rsc_configuration_refusals':len(g['refusal_controls']),'obligations_discharged':0,'holds':['ARM_PHYSICAL_OR_EXTERNAL_EXECUTION','INDEPENDENT_ISA_QUALIFICATION','LIVE_UGK_GRANT','GENERAL_MCIR_CEIR_ADMISSION','MOSAiCOS_ACTIVE_MIGRATION','SELF_HOSTING','GCC_SOURCE_BOOTSTRAP','INDEPENDENT_CCP_BINDING']};dump(out/'summary.json',summary);print(json.dumps({'counts':summary['counts'],'migration':mig,'amcas_obligations':summary['new_amcas_obligations']},sort_keys=True),flush=True);return summary
