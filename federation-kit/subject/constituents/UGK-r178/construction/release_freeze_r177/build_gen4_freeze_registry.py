#!/usr/bin/env python3
"""Build T15 r177/v0.2.0 generation-4 ordered-amendment-chain carry-forward without rewriting T14."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def sha(p): return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
# Rebind current publish registry surfaces after model/proof-tool transition.
pubp=ROOT/'construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json'; pub=json.load(open(pubp))
for b in pub.get('bindings',[]):
    for x in b.get('surfaces',[]): x['sha256']=sha(x['path'])
pub['status']='IDENTITY_FROZEN_FRAME_EXACT_BOUND_GEN4'
pub['identity_freeze']={'release':'r177','version':'0.2.0','generation':4,'standing_effect':'NONE'}
pub['commitment']=hashlib.sha256(b'UGK.PUBLISH_PEDAGOGY.PROTECTED_SURFACE_REGISTRY.v2\0'+canon({k:v for k,v in pub.items() if k!='commitment'})).hexdigest()
pubp.write_text(json.dumps(pub,indent=2,sort_keys=True)+'\n')
# T15 exact carry-forward from immutable T14.
t14p=ROOT/'construction/adversarial_grade/T14/PROTECTED-SURFACE-REGISTRY.json'; t14=json.load(open(t14p)); t15={k:v for k,v in t14.items() if k!='registry_commitment'}
t15['schema']='ugk.adversarial-grade.protected-surface-registry.v14'; t15['baseline_turn']='T15'; t15['baseline_release']='r177'; t15['baseline_version']='0.2.0'; t15['authorization_ref']='construction/release_freeze_r177/R177-F2-GEN4-ORDERED-AMENDMENT-CHAIN-CORRECTION-RECEIPT.json'; t15['claim_disposition']='R177_V0_2_0_IDENTITY_REFREEZE_GEN4_ORDERED_AMENDMENT_CHAIN_MINT_PENDING_EXTERNAL_PROOF_B_PASS'; t15['release_enforced']=True
t15['predecessor_protected_registry']={'turn':'T14','commitment':t14['registry_commitment'],'disposition':t14.get('claim_disposition')}
extra={
 'construction/release_freeze_r177/R177-F2-GEN4-ORDERED-AMENDMENT-CHAIN-CORRECTION-RECEIPT.json','construction/release_freeze_r177/build_gen4_freeze_registry.py','construction/release_freeze_r177/README.md',
 'tools/grbsa/proof_model_b.py','tools/grbsa/PROOF_MODEL_B.md','tools/grbsa/GRBSA_MANIFEST.md','tools/grbsa/continuity_surfaces.json','tools/grbsa/successor_continuity_freeze_gate.py','tools/grbsa/external_proof_b_receipt.py','tools/grbsa/external_proof_b_receipt_gate.py','tools/grbsa/derive_successor_surface.py','tools/grbsa/observed_successor_diff.py',
 'construction/composition_sync/build_model_continuation.py','construction/composition_sync/build_sync_registries.py','construction/composition_sync/PROTECTED-SURFACE-REGISTRY.json','construction/composition_sync/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json','construction/composition_sync/MODEL/COMPILED/GOML-DOMAIN-MODEL.json','construction/composition_sync/MODEL/COMPILED/GSOL-TRANSITION-MODEL.json','construction/composition_sync/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json',
 'construction/pedagogy_publish_closure/build_model_continuation.py','construction/pedagogy_publish_closure/build_sync_registries.py','construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json','construction/pedagogy_publish_closure/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json',
 'ugk/adr.py','ugk/codex/CODEX.md','ugk/codex/CODEX_HASH.txt','ugk/conformance/compositional_orchestration_gate.py','RELEASE.txt','README.md',
 'tools/adversarial/release_sync_gate.py','tools/adversarial/model_realization_sync.py','tools/release/mint_release.sh'
}
for b in t15['bindings']:
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02','AG-ENV-01'}:
        b['surfaces']=sorted(set(b.get('surfaces',[]))|extra)
out=ROOT/'construction/adversarial_grade/T15'; out.mkdir(parents=True,exist_ok=True)
(out/'README.md').write_text('# T15 — r177 identity re-freeze generation 4 / ordered amendment sublinks\n\nCarries immutable T14 forward after independent Proof Model B closed B4 but exposed R177-F2 at B1-amend. The physical r176->r177 archive link now contains two ordered one-record constitutional sublinks: record 30 then record 31. External exact-byte Proof B remains mandatory before mint.\n')
for b in t15['bindings']:
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02','AG-ENV-01'}:
        b['surfaces']=sorted(set(b.get('surfaces',[]))|{'construction/adversarial_grade/T15/README.md'})
reverse={}
for b in t15['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
missing=[r for r in reverse if not (ROOT/r).is_file()]
if missing: raise SystemExit('T15 missing '+repr(missing[:20]))
t15['protected_surface_sha256']={r:sha(r) for r in sorted(reverse)}
t15['registry_commitment']=hashlib.sha256(canon({k:v for k,v in t15.items() if k!='registry_commitment'})).hexdigest()
(out/'PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(t15,indent=2,sort_keys=True)+'\n')
print(json.dumps({'t14_preserved':t14['registry_commitment'],'t15':t15['registry_commitment'],'surfaces':len(reverse),'publish':pub['commitment']},indent=2))
