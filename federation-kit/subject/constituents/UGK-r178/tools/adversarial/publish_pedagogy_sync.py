#!/usr/bin/env python3
"""Release-enforced publish-pedagogy model/realization synchronization for Amendment 31 v3."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT_DEFAULT=Path(__file__).resolve().parents[2]
REG=Path('construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json'); MODEL=Path('construction/pedagogy_publish_closure/MODEL/COMPILED')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dc(domain,v): return hashlib.sha256(domain.encode()+b'\0'+canon(v)).hexdigest()
def verify(root:Path):
    f=[]
    try: reg=json.load(open(root/REG)); idx=json.load(open(root/MODEL/'MODEL-PACKAGE-INDEX.json')); ceir=json.load(open(root/MODEL/'CEIR-REALIZATION-OBLIGATIONS.json'))
    except Exception as e: return False,[f'unreadable:{type(e).__name__}'],{}
    if dc('UGK.PUBLISH_PEDAGOGY.PROTECTED_SURFACE_REGISTRY.v2',{k:v for k,v in reg.items() if k!='commitment'})!=reg.get('commitment'): f.append('registry_commitment_mismatch')
    law=sha(root/'ugk/invariants.py'); led=json.load(open(root/'ugk/amendment_ledger.json')); head=led[-1]['amendment_hash']
    if reg.get('active_law_hash')!=law: f.append('law_mismatch')
    if reg.get('active_amendment_head')!=head: f.append('head_mismatch')
    if idx.get('standing')!='PROPOSED_ZERO_STANDING' or idx.get('standing_effect')!='NONE' or idx.get('compiler_mode')!='RETAINED_SCHEMA_CONTINUATION': f.append('model_standing_or_compiler_boundary_mismatch')
    parent=json.load(open(root/'construction/composition_sync/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json'))['commitment']
    if idx.get('parent_model_package_commitment')!=parent: f.append('model_parent_mismatch')
    ids=[o.get('obligation_id') for o in ceir.get('correspondence_obligations',[])]; bids=[b.get('obligation_id') for b in reg.get('bindings',[])]
    if len(ids)!=14 or sorted(ids)!=sorted(bids): f.append('obligation_set_mismatch')
    for b in reg.get('bindings',[]):
        for x in b.get('surfaces',[]):
            p=root/x['path']
            if not p.is_file(): f.append('missing:'+x['path'])
            elif sha(p)!=x['sha256']: f.append('drift:'+x['path'])
    return not f,f,{'registry_commitment':reg.get('commitment'),'model_package_commitment':idx.get('commitment'),'law_hash':law,'amendment_head':head,'obligations':len(bids),'release_enforced':bool(reg.get('release_enforced'))}
