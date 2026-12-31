#!/usr/bin/env python3
"""Passive byte and oracle replay of Turn 3 evidence; no native execution or authority."""
import sys,collections,json,struct
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcct_common import ROOT,read,sha,digest,need
from mcct.model import root
from mosaic_mcct.hlir2.portable.lower import compile_portable,TARGETS
from mosaic_mcct.hlir2.portable.application import build_upper,SOURCE,LIMIT
from mosaic_mcct.hlir2.portable.campaign import upper_inputs,K34_PIN
from mosaic_mcct.hlir2.native.machine import outcome,SENTINEL
from mosaic_mcct.hlir2.fixtures import cases,oracle
from mosaic_mcct.hlir2.model import evaluate
from mcct_c.elf import inspect
out=Path(sys.argv[1]);s=read(out/'summary.json');counts=collections.Counter();need(s['authority_effect']=='NONE' and s['obligations_discharged']==0,'STANDING')
for r in s['modules']:
 n=r['module'];p=ROOT/'fixtures/hlir2'/f'{n}.hlir' if n!='ascii_upper' else SOURCE;raw=p.read_bytes();d=out/n;vs=read(d/'inputs.json');ex=read(d/'expected.json');need(vs==(upper_inputs() if n=='ascii_upper' else cases(n)),'CASE_ROOT');need(ex==[{'status':'OK','value':list(bytes(v['buf']).upper())} if n=='ascii_upper' else oracle(n,v) for v in vs],'ORACLE');need(all(evaluate(raw,v)==e for v,e in zip(vs,ex)),'MODEL');counts['input_cases']+=len(vs)
 for target in TARGETS:
  f=d/target;q=compile_portable(raw,target);a=q['abi'];receipt=read(f/'receipt.json');need(q['code']==(f/'entry.text.bin').read_bytes() and q['object']==(f/'entry.o').read_bytes() and receipt==q['receipt'] and q['execution_ir']==read(f/'execution-ir.json') and a==read(f/'abi.json'),'EXACT_REGEN');m=r['targets'][target];need(m['code_sha256']==digest(q['code']) and m['object_sha256']==digest(q['object']),'SUMMARY_PIN');obs=read(f/'observations.json');need(root(obs)==m['transcript_root'] and len(obs)==len(vs),'TRANSCRIPT_BIND');need(all(outcome(a,o['status_code'],o['words'])==e and (not o['status_code'] or o['words']==[SENTINEL]*a['output_words']) for o,e in zip(obs,ex)),'OBSERVED_OUTCOME');counts['observations']+=len(obs)
  for fname,reason in [('abi-controls.json','ABI_LENGTH'),('range-controls.json','INPUT_TYPE_OR_RANGE')]:
   cs=read(f/fname);need(all(o['status_code']==a['status_codes'][reason] and o['words']==[SENTINEL]*a['output_words'] for o in cs),'CONTROL');counts['abi_control_records']+=len(cs)
  ew=read(f/'external.json');need(ew==m['external'] and sha(f/'linked.o')==ew['linked_sha256'],'LINK_PIN')
  # Parse linked ELF region independently using the known function symbol record.
  lr=inspect(f/'linked.o',{'mcct_entry':{'size_bytes':len(q['code']),'value_hex':'0','section_index':1}})['regions']['mcct_entry'];need((f/'linked.o').read_bytes()[lr['file_offset']:lr['file_offset']+lr['size_bytes']]==q['code'],'LINK_CODE');counts['object_regions']+=1
  if target=='aarch64_aapcs64':
   ar=inspect(f/'reassembled.o',{'mcct_entry':{'size_bytes':len(q['code']),'value_hex':'0','section_index':2}})['regions']['mcct_entry'];need((f/'reassembled.o').read_bytes()[ar['file_offset']:ar['file_offset']+ar['size_bytes']]==q['code'] and ew['external_arm_reassembly_exact'],'ARM_REASSEMBLY');counts['arm_exact_reassemblies']+=1
  if target=='x86_64_sysv':need(read(f/'host.json')['observations']==obs and all(o['input_unchanged'] and o['buffer_canaries_intact'] for o in obs),'HOST_WITNESS');counts['native_record_count']+=len(obs)
 if n=='ascii_upper':need(read(d/'ucl-outcomes.json')==ex,'UCL_WITNESS');counts['ucl_records']+=len(ex)
mig=out/'migration';p=build_upper();need(p['elf']==(mig/'upper.elf').read_bytes() and p['code']==(mig/'upper.text.bin').read_bytes() and p['receipt']==read(mig/'app-receipt.json'),'APP_REGEN');c=read(mig/'migration-proposal.json');need(root(c)==s['migration']['candidate_root'] and c['historic_archive_sha256']==K34_PIN and c['authority_effect']=='NONE' and not c['active_assembly_membership'],'MIGRATION_STANDING')
for n,r in c['source_members'].items():need(sha(mig/'historical'/n)==r['sha256'],'K34_MEMBER');counts['historic_members']+=1
need(sha(mig/'historic-profile-rebuild')==sha(mig/'historical/old.bin')==s['migration']['historic_profile_rebuild_sha256'],'HISTORIC_REBUILD')
rows=read(mig/'stream-results.json');need(len(rows)==s['migration']['cases'],'STREAM_CASES');need(bytes.fromhex(rows[0]['input_hex'])==(mig/'historical/historic-input.bin').read_bytes() and bytes.fromhex(rows[0]['stdout_hex'])==(mig/'historical/historic-expected.bin').read_bytes(),'HISTORIC_OUTPUT')
for r in rows:
 b=bytes.fromhex(r['input_hex']);valid=len(b)<=LIMIT;exp=b.upper().hex() if valid else '';need(r['status']==(0 if valid else 2) and r['expected_output_hex']==r['stdout_hex']==exp,'STREAM_ORACLE');need(set(r['legacy'])==({'gcc','clang','historic_profile'} if valid else set()) and all(v==exp for v in r['legacy'].values()),'LEGACY_CORRESPONDENCE');counts['stream_records']+=1;counts['legacy_records']+=len(r['legacy'])
need(counts['observations']==s['counts']['native_calls']+s['counts']['arm_model_calls'] and counts['stream_records']==s['migration']['actual_native_processes'] and counts['legacy_records']==s['migration']['legacy_processes'],'TOTALS')
print(json.dumps({'status':'PASS','counts':dict(counts),'summary_sha256':sha(out/'summary.json'),'standing':'INFORMATION_ONLY','authority_effect':'NONE','native_reexecution':'NOT_PERFORMED_BY_PASSIVE_VERIFIER'},sort_keys=True))
