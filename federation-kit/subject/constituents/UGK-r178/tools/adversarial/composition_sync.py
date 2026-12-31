#!/usr/bin/env python3
"""Verify COMP-S-01 retained-schema model, transitions and current realization bindings."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
REG=Path('construction/composition_sync/PROTECTED-SURFACE-REGISTRY.json'); MODEL=Path('construction/composition_sync/MODEL/COMPILED')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dc(d,v):return hashlib.sha256(d.encode()+b'\0'+canon(v)).hexdigest()
def verify(root:Path):
 f=[]
 try:reg=json.load(open(root/REG));idx=json.load(open(root/MODEL/'MODEL-PACKAGE-INDEX.json'));ceir=json.load(open(root/MODEL/'CEIR-REALIZATION-OBLIGATIONS.json'));gsol=json.load(open(root/MODEL/'GSOL-TRANSITION-MODEL.json'))
 except Exception as e:return False,[f'unreadable:{type(e).__name__}'],{}
 if dc('UGK.COMPOSITION_SYNC.PROTECTED_SURFACE_REGISTRY.v3',{k:v for k,v in reg.items() if k!='commitment'})!=reg.get('commitment'):f.append('registry_commitment_mismatch')
 law=sha(root/'ugk/invariants.py'); led=json.load(open(root/'ugk/amendment_ledger.json')); head=led[-1]['amendment_hash']
 if reg.get('active_law_hash')!=law:f.append('law_mismatch')
 if reg.get('active_amendment_head')!=head:f.append('head_mismatch')
 if idx.get('standing')!='PROPOSED_ZERO_STANDING' or idx.get('standing_effect')!='NONE' or idx.get('compiler_mode')!='RETAINED_SCHEMA_CONTINUATION':f.append('model_boundary')
 ids=[o.get('obligation_id') for o in ceir.get('correspondence_obligations',[])]; bids=[b.get('obligation_id') for b in reg.get('bindings',[])]
 if len(ids)!=17 or sorted(ids)!=sorted(bids):f.append('obligation_set_mismatch')
 tids={t.get('transition_id') for t in gsol.get('transitions',[])}
 expected={'DERIVE_ENVIRONMENT','DERIVE_POLICY','DECLARE_PLAN','EXECUTE_LEAF','RESOURCE_HOLD','CHECKPOINT','RESUME','SWITCH_ENVIRONMENT','RUN_QUANTUM','REDECOMPOSE_COMPOSED_LEAF','COMPOSE_CONSTITUTIONAL_SUBLINKS','AGGREGATE'}
 if tids!=expected:f.append('transition_set_mismatch')
 for b in reg.get('bindings',[]):
  for x in b.get('surfaces',[]):
   p=root/x['path']
   if not p.is_file():f.append('missing:'+x['path'])
   elif sha(p)!=x['sha256']:f.append('drift:'+x['path'])
 return not f,f,{'registry_commitment':reg.get('commitment'),'model_package_commitment':idx.get('commitment'),'law_hash':law,'amendment_head':head,'obligations':len(bids),'release_enforced':bool(reg.get('release_enforced'))}
