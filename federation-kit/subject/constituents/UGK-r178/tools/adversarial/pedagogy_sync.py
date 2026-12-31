#!/usr/bin/env python3
"""Verify historical PED-31 model obligations re-bound to the current Amendment-31 frame."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT_DEFAULT=Path(__file__).resolve().parents[2]; REG=Path('construction/pedagogy_publish_closure/PARENT-PEDAGOGY-REBIND-REGISTRY.json'); CEIR=Path('construction/pedagogy_sync/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dc(d,v): return hashlib.sha256(d.encode()+b'\0'+canon(v)).hexdigest()
def verify(root:Path):
 f=[]
 # The verifier is callable against an arbitrary extracted subject root.  Establish that
 # root explicitly before importing runtime probes; do not rely on the caller's cwd/sys.path.
 root_s=str(root.resolve())
 if root_s not in sys.path: sys.path.insert(0,root_s)
 try: reg=json.load(open(root/REG)); ceir=json.load(open(root/CEIR))
 except Exception as e:return False,[f'unreadable:{type(e).__name__}'],{}
 if dc('UGK.PEDAGOGY_SYNC.CURRENT_FRAME_REBIND.v2',{k:v for k,v in reg.items() if k!='commitment'})!=reg.get('commitment'):f.append('commitment_mismatch')
 law=sha(root/'ugk/invariants.py'); led=json.load(open(root/'ugk/amendment_ledger.json')); head=led[-1]['amendment_hash']
 if reg.get('active_law_hash')!=law:f.append('law_mismatch')
 if reg.get('active_amendment_head')!=head:f.append('head_mismatch')
 ids=[o.get('obligation_id') for o in ceir.get('correspondence_obligations',[])]; bids=[b.get('obligation_id') for b in reg.get('bindings',[])]
 if len(ids)!=12 or sorted(ids)!=sorted(bids):f.append('obligation_set_mismatch')
 for b in reg.get('bindings',[]):
  for x in b.get('surfaces',[]):
   p=root/x['path']
   if not p.is_file():f.append('missing:'+x['path'])
   elif sha(p)!=x['sha256']:f.append('drift:'+x['path'])
 try:
  from ugk.core.srsa import srsa_vector
  from ugk.kernel import GovernanceKernel
  k=GovernanceKernel(); k.open_session(); lsa=srsa_vector(k)['LSA']
  if not lsa['lit'] or 'no authority' not in lsa['note'].lower():f.append('lsa_boundary')
 except Exception as e:f.append('lsa:'+type(e).__name__)
 return not f,f,{'registry_commitment':reg.get('commitment'),'law_hash':law,'amendment_head':head,'schema_hash':reg.get('active_schema_hash'),'legend_hash':reg.get('active_legend_hash'),'release_enforced':bool(reg.get('release_enforced'))}
