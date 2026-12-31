#!/usr/bin/env python3
"""Release-enforced exact synchronization for Amendment-30 JAS + LEG activation."""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
HERE=Path(__file__).resolve(); DEFAULT_ROOT=HERE.parents[2]
if str(DEFAULT_ROOT) not in sys.path: sys.path.insert(0,str(DEFAULT_ROOT))
REG_REL=Path('construction/legitimacy/ACTIVATION/PROTECTED-SURFACE-REGISTRY.json')
CEIR_REL=Path('construction/legitimacy/ACTIVATION/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json')
AMEND_REL=Path('construction/legitimacy/ACTIVATION/ADMISSION/AMENDMENT-30-ADMISSION.json')
ASR_REL=Path('construction/legitimacy/ACTIVATION/EVIDENCE/AMENDMENT-30-DEMONSTRATIVE-EXACT-ASR.json')
AUTH_REL=Path('construction/legitimacy/ACTIVATION/GOVERNOR-AUTHORIZATION.json')
GOORRT_REL=Path('construction/legitimacy/ACTIVATION/MODEL/COMPILED/GOORRT-FINDING.json')
EXPECTED_PREDECESSOR='ea9b17a9a35501a306c71e3ee01328ef46781b6f86e740844ae37dd27d2e0737'
EXPECTED_LAW='53a783482a683a053539658586498200222838950c10a3f87ddb6e4251657349'
EXPECTED_SCHEMA='69ead67c6245d72be122ecc8c5bab3bc40360898ac4174695f14e9dda2ed86bf'
EXPECTED_HEAD='d2d8fdae24101687e5a30b5e6605fb148726836204ce1752631f152ceced37e6'
EXPECTED_K=2

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dcommit(domain,v): return hashlib.sha256(domain.encode()+b'\0'+canon(v)).hexdigest()

def verify(root:Path):
    failures=[]
    def fail(x): failures.append(x)
    try:
        reg=json.load(open(root/REG_REL)); ceir=json.load(open(root/CEIR_REL)); amend=json.load(open(root/AMEND_REL)); demo=json.load(open(root/ASR_REL)); auth=json.load(open(root/AUTH_REL)); gf=json.load(open(root/GOORRT_REL))
    except Exception as e: return False,[f'unreadable:{type(e).__name__}'],{}
    body={k:v for k,v in reg.items() if k!='commitment'}
    if dcommit('UGK.LEGITIMACY.ACTIVATION.PROTECTED_SURFACE_REGISTRY.v1',body)!=reg.get('commitment'): fail('registry_commitment_mismatch')
    if reg.get('predecessor_r176_sha256')!=EXPECTED_PREDECESSOR: fail('predecessor_binding_mismatch')
    if reg.get('active_law_hash')!=EXPECTED_LAW or sha(root/'ugk/invariants.py')!=EXPECTED_LAW: fail('active_law_mismatch')
    try:
        from ugk.storage.store import EXPECTED_SCHEMA_HASH
        if EXPECTED_SCHEMA_HASH!=EXPECTED_SCHEMA: fail('active_schema_anchor_mismatch')
    except Exception: fail('active_schema_unreadable')
    if reg.get('active_schema_hash')!=EXPECTED_SCHEMA: fail('registry_schema_mismatch')
    led=json.load(open(root/'ugk/amendment_ledger.json'))
    if len(led)!=30 or led[-1].get('amendment_hash')!=EXPECTED_HEAD: fail('amendment_head_mismatch')
    if amend.get('record_number')!=30 or not amend.get('is_admissible') or amend.get('era_before')!='UGK-ERA-1' or amend.get('era_after')!='UGK-ERA-1' or amend.get('refounding_invoked'): fail('amendment30_disposition_mismatch')
    # Compile can describe correspondence but cannot self-activate.
    if gf.get('correspondence')!='PASS' or gf.get('may_admit') is not False or gf.get('may_activate') is not False: fail('goorrt_self_ratification_boundary_mismatch')
    # Separate Governor authority must explicitly cover law+schema activation, without authorizing Refounding/mint identity.
    atxt=json.dumps(auth,sort_keys=True)
    if 'LEG-S-01' not in atxt or 'LEG-S-05' not in atxt: fail('governor_leg_authorization_missing')
    # Voluntary natural ASR datapoint: exact, complete, k>=2, explicitly demonstrative under head-29.
    a=demo.get('assessment',{})
    if not demo.get('pass') or not demo.get('demonstrative_not_retroactively_required') or demo.get('retroactive_requirement') is not False: fail('demonstrative_asr_status_mismatch')
    if a.get('result')!='PASS' or a.get('check_level')!='ASRVerifiedExact' or not a.get('complete_search') or a.get('subject_only_sufficient_route_found'): fail('demonstrative_exact_asr_not_closed')
    if int(a.get('minimum_rank_theta_over_decisive_sets') or 0)<EXPECTED_K or demo.get('constitutional_parameter_k')!=EXPECTED_K: fail('constitutional_k_not_met')
    rd=demo.get('reviewer_theta_disposition',{})
    if rd.get('independence_standing')!='NOT_ESTABLISHED' or rd.get('rank_theta_contribution')!=0: fail('reviewer_independence_laundered')
    # Compiled obligation set is complete and every binding is exact/current.
    ids=[x.get('obligation_id') for x in ceir.get('correspondence_obligations',[])]
    bids=[x.get('obligation_id') for x in reg.get('legitimacy_bindings',[])]
    if len(ids)!=26 or len(set(ids))!=26 or sorted(ids)!=sorted(bids): fail('legitimacy_obligation_set_mismatch')
    jids=[x.get('obligation_id') for x in reg.get('jas_bindings',[])]
    if len(jids)!=28 or len(set(jids))!=28: fail('jas_obligation_set_mismatch')
    for family in ('jas_bindings','legitimacy_bindings'):
        for b in reg.get(family,[]):
            surfaces=b.get('current_candidate_surfaces',[]) if family=='jas_bindings' else b.get('surfaces',[])
            if not surfaces and not b.get('turn2_external_binding'): fail('empty_binding:'+str(b.get('obligation_id')))
            for s in surfaces:
                p=root/s.get('path','')
                if not p.is_file(): fail('missing_surface:'+str(s.get('path')))
                elif sha(p)!=s.get('sha256'): fail('surface_hash_mismatch:'+str(s.get('path')))
    return not failures,failures,{'registry_commitment':reg.get('commitment'),'jas_obligations':len(jids),'legitimacy_obligations':len(bids),'amendment_head':EXPECTED_HEAD,'law_hash':EXPECTED_LAW,'schema_hash':EXPECTED_SCHEMA,'release_enforced':True}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--root',default=str(DEFAULT_ROOT)); a=ap.parse_args(); ok,f,d=verify(Path(a.root).resolve()); print(json.dumps({'pass':ok,'failures':f,**d},indent=2,sort_keys=True)); return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
