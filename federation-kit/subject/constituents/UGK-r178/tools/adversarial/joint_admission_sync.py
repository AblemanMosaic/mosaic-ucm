#!/usr/bin/env python3
"""Release-enforced verification of the Turn-4 GSOL/GOORRT joint-admission model↔realization registry."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

REGISTRY_REL=Path('construction/goorrt_joint_admission/T4/TURN4-PROTECTED-SURFACE-REGISTRY.json')
SYNC_REL=Path('construction/goorrt_joint_admission/T4/TURN4-SYNC-COURT.json')
TURN1_OBL_REL=Path('construction/goorrt_joint_admission/T3/INPUTS/TURN1-LAW/REALIZATION_OBLIGATIONS.json')
TURN2_SRC_REL=Path('construction/goorrt_joint_admission/T4/INPUTS/TURN2/IMPLEMENTATION-SOURCE-REGISTRY.json')
TURN2_MAP_REL=Path('construction/goorrt_joint_admission/T4/INPUTS/TURN2/TURN2-REALIZATION-MAP.json')
EXPECTED_T1_OBL_COMMIT='4d8d82d97f2787f2b57b0e1f6eccdfd80446fdaab0d39ff09d77da0cac90eb7f'
EXPECTED_T2_CANDIDATE='44995e6e682c8c3f22fc70811062c4552f4d10034f2c5e74d72305416b4724a0'
EXPECTED_T2_IMPL='afd23fb742d2445ad2aba30be54ac3c07252987307507e2d2b1599eca92c9946'
EXPECTED_LAW='cfda189013a4c339b31006067c43f4a34fc0d9f0528593be1e1410add29d7f20'
EXPECTED_AMENDMENT='476bf5b85b4e5fcf1a0262cd48ff16a1209b8419c8aff58499b7d4e39777ac5a'
EXPECTED_TURN2_FILES={
 str(TURN2_SRC_REL):'692b8354c44422cdd3c75fc69d44c5a9102c03f863f19e3c615e5a64abddb75d',
 str(TURN2_MAP_REL):'7152870ddce3407adfdc7d15e05f437ab61fa86fb172619da27742d0adece09b',
 'construction/goorrt_joint_admission/T4/INPUTS/TURN2/TURN2-SEMANTIC-COURT.json':'bdc6a9743c5fae1e81c70a13de710f62eb2e0f7c3653ae73646da4c76401b7f9',
 'construction/goorrt_joint_admission/T4/INPUTS/TURN2/COURT-IMPLEMENTATION-REGISTRY.json':'489fff4f08a21e70378c3426f86e277faf4ff91a528ecf4142c1c21e465ffe3e',
}

def sha(p:Path)->str: return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v)->bytes: return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dcommit(domain:str,v)->str: return hashlib.sha256(domain.encode()+b'\0'+canon(v)).hexdigest()

def verify(root:Path):
    failures=[]
    def fail(s): failures.append(s)
    try:
        reg=json.loads((root/REGISTRY_REL).read_text())
        sync=json.loads((root/SYNC_REL).read_text())
        t1=json.loads((root/TURN1_OBL_REL).read_text())
        t2s=json.loads((root/TURN2_SRC_REL).read_text())
        t2m=json.loads((root/TURN2_MAP_REL).read_text())
    except Exception as exc:
        return False,[f'unreadable:{type(exc).__name__}'],{}
    body=dict(reg); c=body.pop('commitment',None)
    if dcommit('UGK.T4.PROTECTED_SURFACE_REGISTRY.v1',body)!=c: fail('registry_commitment_mismatch')
    sb=dict(sync); sc=sb.pop('commitment',None)
    if dcommit('UGK.T4.INTEGRATED_SYNC_COURT.v1',sb)!=sc: fail('sync_commitment_mismatch')
    if sync.get('protected_surface_registry_commitment')!=c: fail('sync_registry_crosslink_mismatch')
    # Frozen constitutional model itself must remain exact.
    if t1.get('commitment')!=EXPECTED_T1_OBL_COMMIT: fail('turn1_obligation_commitment_mismatch')
    tids=[x.get('id') for x in t1.get('obligations',[])]
    bids=[x.get('obligation_id') for x in reg.get('bindings',[])]
    if len(tids)!=28 or len(set(tids))!=28: fail('turn1_obligation_set_invalid')
    if sorted(tids)!=sorted(bids) or len(bids)!=len(set(bids)): fail('registry_obligation_set_mismatch')
    # Exact external semantic component evidence copied into the release construction tree.
    for rel,h in EXPECTED_TURN2_FILES.items():
        p=root/rel
        if not p.is_file(): fail('missing_turn2_evidence:'+rel)
        elif sha(p)!=h: fail('turn2_evidence_hash_mismatch:'+rel)
    if t2s.get('implementation_root')!=EXPECTED_T2_IMPL: fail('turn2_implementation_root_mismatch')
    if t2m.get('implemented_count')!=16 or t2m.get('total_turn2_obligations')!=16: fail('turn2_obligation_count_mismatch')
    if reg.get('turn2_candidate_sha256')!=EXPECTED_T2_CANDIDATE: fail('turn2_candidate_binding_mismatch')
    # Current constitutional frame.
    if sha(root/'ugk/invariants.py')!=EXPECTED_LAW: fail('active_law_mismatch')
    try: led=json.loads((root/'ugk/amendment_ledger.json').read_text())
    except Exception: led=[]
    if not led or led[-1].get('amendment_hash')!=EXPECTED_AMENDMENT: fail('amendment_head_mismatch')
    if len(reg.get('bindings',[]))!=28: fail('binding_count_mismatch')
    # Every current protected realization surface is exact; every external-only binding names Turn2.
    for b in reg.get('bindings',[]):
        local=b.get('current_candidate_surfaces',[]); ext=b.get('turn2_external_binding')
        if not local and not ext: fail('empty_binding:'+str(b.get('obligation_id')))
        for s in local:
            rel=s.get('path'); p=root/rel
            if not p.is_file(): fail('missing_surface:'+str(rel))
            elif sha(p)!=s.get('sha256'): fail('surface_hash_mismatch:'+str(rel))
        if ext and ext.get('candidate_sha256')!=EXPECTED_T2_CANDIDATE: fail('external_candidate_mismatch:'+str(b.get('obligation_id')))
    if sync.get('obligations_total')!=28 or sync.get('obligations_bound')!=28 or sync.get('unbound_obligations')!=[]:
        fail('sync_obligation_closure_mismatch')
    if 'unmarked legacy' not in sync.get('claim_boundary','').lower(): fail('legacy_boundary_not_declared')
    return not failures, failures, {'registry_commitment':c,'sync_commitment':sc,'obligations':len(bids),'release_enforced':True}

def main():
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument('--root',default=str(Path(__file__).resolve().parents[2])); a=ap.parse_args()
    ok,failures,d=verify(Path(a.root).resolve())
    print(json.dumps({'pass':ok,'failures':failures,**d},indent=2,sort_keys=True)); return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
