#!/usr/bin/env python3
"""Build r177/v0.2.0 identity-freeze carry-forward without rewriting T13 history."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def sha(p): return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dc(domain,v): return hashlib.sha256(domain.encode()+b'\0'+canon(v)).hexdigest()
# Rebind current publish-pedagogy registry to unchanged model + frozen identity surfaces.
pubp=ROOT/'construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json'
pub=json.load(open(pubp))
pubped13_extra={
 'tools/grbsa/derive_successor_surface.py','tools/grbsa/external_proof_b_receipt.py','tools/grbsa/external_proof_b_receipt_gate.py',
 'construction/release_freeze_r177/R177-F1-CONTINUITY-SURFACE-CORRECTION-RECEIPT.json',
 'construction/release_freeze_r177/R177-F1-GEN3-UPSTREAM-CORRESPONDENCE-CORRECTION-RECEIPT.json','construction/release_freeze_r177/R177-F1-GEN3-UPSTREAM-CORRESPONDENCE-CORRECTION-RECEIPT.json','tools/grbsa/observed_successor_diff.py','tools/release/mint_release.sh'
}
for b in pub.get('bindings',[]):
    if b.get('obligation_id')=='PUBPED-31-13':
        have={x['path'] for x in b.get('surfaces',[])}
        for rel in sorted(pubped13_extra-have): b.setdefault('surfaces',[]).append({'path':rel,'sha256':sha(rel)})
        b['surfaces']=sorted(b['surfaces'],key=lambda x:x['path'])
    for x in b.get('surfaces',[]):
        x['sha256']=sha(x['path'])
pub['status']='IDENTITY_FROZEN_FRAME_EXACT_BOUND'
pub['identity_freeze']={'release':'r177','version':'0.2.0','standing_effect':'NONE'}
pub['commitment']=dc('UGK.PUBLISH_PEDAGOGY.PROTECTED_SURFACE_REGISTRY.v1',{k:v for k,v in pub.items() if k!='commitment'})
pubp.write_text(json.dumps(pub,indent=2,sort_keys=True)+'\n')
# T14 exact carry-forward. T13 is immutable historical pre-freeze state.
t13p=ROOT/'construction/adversarial_grade/T13/PROTECTED-SURFACE-REGISTRY.json'
t13=json.load(open(t13p)); t14={k:v for k,v in t13.items() if k!='registry_commitment'}
t14['schema']='ugk.adversarial-grade.protected-surface-registry.v13'
t14['baseline_turn']='T14'; t14['baseline_release']='r177'; t14['baseline_version']='0.2.0'
t14['authorization_ref']='construction/release_freeze_r177/IDENTITY-FREEZE-RECEIPT.json'
t14['claim_disposition']='R177_V0_2_0_IDENTITY_REFREEZE_GEN3_MODEL_COMPLETE_SURFACE_MINT_PENDING_EXTERNAL_DIFF_AND_PROOF_B_PASS'
t14['release_enforced']=True
t14['predecessor_protected_registry']={'turn':'T13','commitment':t13['registry_commitment'],'disposition':t13.get('claim_disposition')}
extra={
 'construction/release_freeze_r177/IDENTITY-FREEZE-RECEIPT.json',
 'construction/release_freeze_r177/README.md',
 'construction/release_freeze_r177/PRE-FREEZE-PUBLISH-PEDAGOGY-REGISTRY.json',
 'construction/release_freeze_r177/build_freeze_registry.py',
 'construction/release_freeze_r177/R177-F1-CONTINUITY-SURFACE-CORRECTION-RECEIPT.json',
 'construction/release_freeze_r177/R177-F1-GEN3-UPSTREAM-CORRESPONDENCE-CORRECTION-RECEIPT.json',
 'construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json',
 'tools/adversarial/model_realization_sync.py','tools/adversarial/release_sync_gate.py',
 'tools/grbsa/continuity_surfaces.json','tools/grbsa/successor_continuity_freeze_gate.py','tools/grbsa/derive_successor_surface.py',
 'tools/grbsa/external_proof_b_receipt.py','tools/grbsa/external_proof_b_receipt_gate.py','tools/grbsa/observed_successor_diff.py','construction/composition_sync/PROTECTED-SURFACE-REGISTRY.json','construction/composition_sync/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json','construction/pedagogy_publish_closure/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json','tools/release/mint_release.sh','RELEASE.txt'
}
for b in t14['bindings']:
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02','AG-ENV-01'}:
        b['surfaces']=sorted(set(b.get('surfaces',[]))|extra)
reverse={}
for b in t14['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
missing=[r for r in reverse if not (ROOT/r).is_file()]
if missing: raise SystemExit('T14 missing '+repr(missing[:20]))
t14['protected_surface_sha256']={r:sha(r) for r in sorted(reverse)}
t14['registry_commitment']=hashlib.sha256(canon({k:v for k,v in t14.items() if k!='registry_commitment'})).hexdigest()
out=ROOT/'construction/adversarial_grade/T14'; out.mkdir(parents=True,exist_ok=True)
(out/'README.md').write_text('# T14 — r177 identity re-freeze generation 3 / UGK v0.2.0\n\nCarries T13 forward without rewriting pre-freeze history. Generation 1 failed external Proof B on 21 undeclared paths; generation 2 failed on the remaining shared commitment substrate ugk/orchestration/canonical.py because COMP correspondence under-modeled its own root provider. Generation 3 binds that substrate upstream, derives the 89-path terminal intent surface, and requires independent exact-byte observed-diff confinement plus full Proof Model B PASS before mint. Release identity remains r177 and software version remains v0.2.0; recurrence and external admission remain subsequent external obligations.\n')
# README was created after reverse set; include it in synchronized surfaces through global bindings.
for b in t14['bindings']:
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02','AG-ENV-01'}:
        if 'construction/adversarial_grade/T14/README.md' not in b['surfaces']:
            b['surfaces'].append('construction/adversarial_grade/T14/README.md'); b['surfaces']=sorted(b['surfaces'])
reverse={}
for b in t14['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
t14['protected_surface_sha256']={r:sha(r) for r in sorted(reverse)}
t14['registry_commitment']=hashlib.sha256(canon({k:v for k,v in t14.items() if k!='registry_commitment'})).hexdigest()
(out/'PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(t14,indent=2,sort_keys=True)+'\n')
print(json.dumps({'publish_rebind':pub['commitment'],'t13_preserved':t13['registry_commitment'],'t14':t14['registry_commitment'],'surfaces':len(reverse)},indent=2))
