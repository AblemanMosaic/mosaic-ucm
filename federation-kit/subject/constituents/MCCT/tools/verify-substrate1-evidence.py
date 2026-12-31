#!/usr/bin/env python3
"""Passive verification: regenerate source fixtures and projections; never execute archived ELFs."""
import argparse,sys,json,zipfile
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,sha,digest,need
from mcct.model import root
from mosaic_mcct.substrate1.api import decode_result,source,NAMES
from mosaic_mcct.substrate1.fixtures import vm_cases,raw_hash_cases,OPS
from mosaic_mcct.substrate1.campaign import envelope_controls
from mosaic_mcct.substrate1.sources import bind_sources,inventory,hash_preimages
from mosaic_mcct.selfhost2.trace import reference_trace
from mosaic_mcct.selfhost3.api import seed
from mosaic_mcct.selfhost.campaign import verify_elf
p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);p.add_argument('--private',required=True,type=Path);p.add_argument('--parent-history',required=True,type=Path);p.add_argument('--work',required=True,type=Path);a=p.parse_args();e=a.evidence;s=read(e/'summary.json');need(s['standing']=='INFORMATION_ONLY' and s['authority_effect']=='NONE','BOUNDARY')
deps,bind=bind_sources(a.private,a.work);need(bind==read(e/'dependencies.json'),'BINDINGS');inv=inventory(deps);need(inv==read(e/'source-inventory.json') and root(inv)==s['source_inventory_root'],'SOURCE_INVENTORY');need(inv==read(ROOT/'spec/substrate1-source-surfaces.json'),'SOURCE_LOCK')
from ucm.native_core import build_native_program,lower_native_program,execute_native_reference,native_core_profile
from uclop.canonical import Refusal
from uclsh.canonical import sha256_bytes
need(read(e/'ucm-native-profile.json')==native_core_profile(),'UCM_PROFILE')
boot=read(e/'bootstrap.json');seedr=seed('compact');need((e/'bootstrap/compiler.hlir').read_bytes()==seedr['source'] and (e/'bootstrap/seed.elf').read_bytes()==seedr['elf'],'SEED_IDENTITY');need(boot==s['bootstrap'],'BOOT_SUMMARY');need(sha(e/'bootstrap/stage2.elf')==sha(e/'bootstrap/stage3.elf')==boot['stage2_sha256']==boot['stage3_sha256'],'BOOT_IDENTITY')
pin=next(r for r in read(ROOT/'spec/history-lock.json') if r['file']==a.parent_history.name);need(sha(a.parent_history)==pin['sha256'] and a.parent_history.name=='MCCT-0.8.0a1-EVIDENCE-AND-HISTORY.zip','PARENT_PIN')
with zipfile.ZipFile(a.parent_history) as z:need(z.read('MCCT-0.8.0a1-EVIDENCE-HISTORY/sh3/clean-out/bootstrap/compact/stage2.elf')==(e/'bootstrap/stage2.elf').read_bytes(),'PARENT_FIXED_POINT')
comps=read(e/'components.json');need(comps==s['components'] and [r['name'] for r in comps]==list(NAMES),'COMPONENTS')
for r in comps:
 d=e/r['name'];raw=source(r['name']);need((d/'source.hlir').read_bytes()==raw and digest(raw)==r['source_sha256'],'COMPONENT_SOURCE');need((d/'typed.bin').read_bytes()==reference_trace(raw) and sha(d/'typed.bin')==r['typed_sha256'],'TYPED_TRACE');code=(d/'entry.text.bin').read_bytes();elf=(d/'entry.elf').read_bytes();need(sha(d/'entry.elf')==r['elf_sha256'] and digest(code)==r['code_sha256'] and len(elf)==r['bytes'] and verify_elf(elf,code)==read(d/'elf-check.json'),'COMPONENT_ARTIFACT')
for n in ('gcc','clang'):
 b=read(e/'c-witnesses'/f'{n}.build.json');need(b['source_sha256']==sha(deps['UCM']/'native/ucm_native_core.c')==sha(e/'c-witnesses/ucm_native_core.c') and b['binary_sha256']==sha(e/'c-witnesses'/f'{n}.elf'),'C_WITNESS')
hr=read(e/'hash-cases.json');hf=[(n,'RAW_BYTES',b,sha256_bytes(b)) for n,b in raw_hash_cases()]+list(hash_preimages());need(len(hr)==len(hf)==s['hash_cases'] and root(hr)==s['hash_root'],'HASH_DENOMINATOR')
for r,(n,k,b,h) in zip(hr,hf):need(r=={'name':n,'profile':k,'preimage_hex':b.hex(),'preimage_bytes':len(b),'expected_sha256':h,'native_sha256':digest(b),'exit_status':0},'HASH_CASE:'+n)
need(read(e/'hash-limit.json')=={'input_bytes':131073,'status':2,'output_hex':''},'HASH_LIMIT')
rows=read(e/'vm-cases.json');fx=list(vm_cases());need(len(rows)==len(fx)==s['vm_programs'] and root(rows)==s['vm_root'],'VM_DENOMINATOR')
for r,c in zip(rows,fx):
 pr=build_native_program(program_id=c['name'],registers=c['registers'],max_steps=c['max_steps'],instructions=c['instructions'],expected_result_i64=c['expected_result_i64']);raw=lower_native_program(pr);h=digest(raw);need(r['case']==c['name'] and r['program']==pr and r['projection_hex']==raw.hex() and r['projection_sha256']==h,'PROJECTION')
 if c['expected_refusal'] is None:want={'program_sha256':h,'result_i64':c['expected_result_i64'],'status':'PASS','steps':c['expected_steps']}
 else:want={'status':'REFUSED','reason':c['expected_refusal']}
 try:ref=execute_native_reference(pr)
 except Refusal as ex:ref={'status':'REFUSED','reason':ex.code}
 act=decode_result(bytes.fromhex(r['native_output_hex']),h,c['expected_result_i64'] if not c['expected_refusal'] else None);act.pop('authority_effect',None);need(want==r['expected']==r['python']==ref==r['native']==act and r['native_exit']==0,'VM_OUTCOME:'+c['name'])
 for n in ('gcc','clang'):
  v=r['c'][n]
  if want['status']=='PASS':need(v['status']==0 and json.loads(bytes.fromhex(v['stdout_hex']))==want and v['stderr']=='','C_OUTCOME')
  else:need(v['status']==3 and v['stdout_hex']=='' and v['stderr'].strip()==want['reason'],'C_REFUSAL')
controls=read(e/'envelope-controls.json');base=build_native_program(program_id='boundary',registers=[],max_steps=2,instructions=[{'op':'PUSH','arg':1},{'op':'HALT'}],expected_result_i64=1);raw=lower_native_program(base);ex=list(envelope_controls(raw));need(len(controls)==len(ex)==s['envelope_controls'] and root(controls)==s['envelope_root'],'CONTROL_DENOMINATOR')
for r,(n,b,why) in zip(controls,ex):need(r['name']==n and r['input_hex']==b.hex() and r['native_status']!=0 and r['native_output_hex']=='' and r['c_expected_reason']==why and all(v['status']==3 and v['stdout_hex']=='' and v['stderr'].strip()==why for v in r['c'].values()),'ENVELOPE_CONTROL')
meta=read(e/'expected-metadata-boundary.json');need(meta['wire_equal'] and meta['source_roots'][0]!=meta['source_roots'][1] and meta['wire_sha256']==digest(raw) and meta['receiver_disposition']==meta['reference_disposition']=='NATIVE_EXPECTED_RESULT_MISMATCH','EXPECTED_METADATA')
from mosaic_mcct.substrate1.governance import compile_contracts
need(compile_contracts([*comps,{'source_inventory_root':root(inv),'dependency_bindings':bind}])==read(e/'governance.json'),'GOVERNANCE_REPLAY')
need(not read(e/'mcir-hold.json')['result']['admission_ready'],'MCIR_HOLD')
need(set(s['opcodes_exercised'])==set(OPS) and s['vm_successes']+s['vm_refusals']==len(rows),'COUNTS')
print(json.dumps({'status':'PASS','component_artifacts':len(comps),'vm_records':len(rows),'c_execution_records':2*len(rows),'hash_records':len(hr),'envelope_records':len(controls),'fresh_python_reference_replay':len(rows),'archived_binaries_executed':0,'authority_effect':'NONE'},sort_keys=True,indent=2))
