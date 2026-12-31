#!/usr/bin/env python3
"""Rebind current r178 correspondence registries and build T16 without rewriting T15 history."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def sha(rel): return hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def domain_commit(domain,v): return hashlib.sha256(domain.encode()+b'\0'+canon(v)).hexdigest()
def rebind(path,domain,status):
    p=ROOT/path; d=json.load(open(p))
    for b in d.get('bindings',[]):
        for x in b.get('surfaces',[]):
            rel=x['path']
            if not (ROOT/rel).is_file(): raise SystemExit('missing current surface '+rel)
            x['sha256']=sha(rel)
    d['status']=status
    d['commitment']=domain_commit(domain,{k:v for k,v in d.items() if k!='commitment'})
    p.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n'); return d

# Current-frame rebinds; model semantics remain the admitted A31/COMP/PUBPED parents.
ped=rebind('construction/pedagogy_publish_closure/PARENT-PEDAGOGY-REBIND-REGISTRY.json','UGK.PEDAGOGY_SYNC.CURRENT_FRAME_REBIND.v2','R178_FRAME_STATIONARY_CURRENT_REBIND')
comp=rebind('construction/composition_sync/PROTECTED-SURFACE-REGISTRY.json','UGK.COMPOSITION_SYNC.PROTECTED_SURFACE_REGISTRY.v3','R178_FRAME_STATIONARY_CURRENT_REBIND')
pub=rebind('construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json','UGK.PUBLISH_PEDAGOGY.PROTECTED_SURFACE_REGISTRY.v2','R178_FRAME_STATIONARY_CURRENT_REBIND')

model=json.load(open(ROOT/'construction/release_r178/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json'))
ceir=json.load(open(ROOT/'construction/release_r178/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json'))
M={
 'R178-01':['ugk/orientation.py','ugk/self_description.py','ugk/cli.py'],
 'R178-02':['ugk/orientation.py','ugk/conformance/orientation_surface_gate.py','ugk/cli.py'],
 'R178-03':['ugk/cli.py','ugk/conformance/health_surface_gate.py'],
 'R178-04':['ugk/cgp/srsa.py','ugk/core/srsa.py','ugk/invariants.py','ugk/conformance/srsa_vector_gate.py'],
 'R178-05':['README.md','readme_gen.py','SKILL.md','docs/CAPABILITY_REGISTER.md','tools/capability_projection_gen.py','GLOSSARY.json','GLOSSARY.md','IMPLEMENTATION_CODEX.md','ugk/orientation.py','tools/grbsa/successor_continuity_freeze_gate.py','tools/grbsa/external_proof_b_receipt.py','tools/grbsa/external_proof_b_receipt_gate.py'],
 'R178-06':['RELEASE.txt','ugk/orientation.py','README.md','SKILL.md','tools/release/mint_provenance.py'],
 'R178-07':['tools/release/release_emission_selftest.py','tools/release/mint_release.sh','tools/smh/emit_release_receipt.py'],
 'R178-08':['ugk/conformance/orientation_surface_gate.py','ugk/conformance/health_surface_gate.py','ugk/conformance/pedagogical_acceptance_gate.py','ugk/conformance/run_gates_batch.py'],
 'R178-09':['ugk/invariants.py','ugk/storage/binding.py','ugk/amendment_ledger.json','RELEASE.txt','construction/release_r178/R178-HARDENING-RECEIPT.json'],
 'R178-10':['tools/grbsa/r178_successor_surface.py','tools/grbsa/r178_observed_diff.py','tools/grbsa/r178_successor_continuity_gate.py','tools/grbsa/r178_proof_b_receipt.py','tools/grbsa/r178_proof_b_receipt_gate.py','tools/grbsa/proof_model_b.py','tools/grbsa/continuity_surfaces.json','tools/grbsa/successor_continuity_freeze_gate.py','tools/release/mint_release.sh'],
}
bindings=[]
for o in ceir['correspondence_obligations']:
    oid=o['obligation_id']; rels=sorted(set(M[oid])); missing=[r for r in rels if not (ROOT/r).is_file()]
    if missing: raise SystemExit(oid+' missing '+repr(missing))
    bindings.append({'obligation_id':oid,'description':o['description'],'status':'EXACT_BOUND_R178_FRAME','surfaces':[{'path':r,'sha256':sha(r)} for r in rels]})
# Tight successor intent: only UGK-internal files authorized to change in this successor.
intent=sorted({
 'ugk/__init__.py','ugk/adr.py','ugk/cgp/srsa.py','ugk/cli.py','ugk/orientation.py','ugk/self_description.py',
 'ugk/conformance/health_surface_gate.py','ugk/conformance/orientation_surface_gate.py','ugk/conformance/pedagogical_acceptance_gate.py','ugk/conformance/run_gates_batch.py',
 'ugk/codex/CODEX.md','ugk/codex/CODEX_HASH.txt',
})
for r in intent:
    if not (ROOT/r).is_file(): raise SystemExit('r178 intent missing '+r)
r178={'schema':'ugk.release-r178.protected-surface-registry.v1','status':'R178_IDENTITY_FROZEN_FRAME_STATIONARY_EXACT_BOUND','release':'r178','version':'0.2.0','predecessor_release':'r177','predecessor_sha256':'2510f1f750b3a17ca0feb91399e0991d02aba029b11007f834d9c0a9bf11058c','model_package_commitment':model['commitment'],'compiled_obligations_commitment':ceir['commitment'],'obligation_count':len(bindings),'bindings':bindings,'continuity_intent_paths':intent,'release_enforced':True,'standing_effect':'NONE','claim_boundary':'r178 is frame-stationary onboarding/diagnostic/pedagogy/tooling hardening. Intent does not prove observed byte confinement or publication standing.'}
r178['commitment']=domain_commit('UGK.R178.PROTECTED_SURFACE_REGISTRY.v1',{k:v for k,v in r178.items() if k!='commitment'})
out=ROOT/'construction/release_r178/PROTECTED-SURFACE-REGISTRY.json'; out.write_text(json.dumps(r178,indent=2,sort_keys=True)+'\n')

# T16 carries immutable T15 forward. No historical registry is rewritten.
t15=json.load(open(ROOT/'construction/adversarial_grade/T15/PROTECTED-SURFACE-REGISTRY.json')); t16={k:v for k,v in t15.items() if k!='registry_commitment'}
t16['schema']='ugk.adversarial-grade.protected-surface-registry.v15'; t16['baseline_turn']='T16'; t16['baseline_release']='r178'; t16['baseline_version']='0.2.0'; t16['authorization_ref']='construction/release_r178/R178-HARDENING-RECEIPT.json'; t16['claim_disposition']='R178_V0_2_0_FRAME_STATIONARY_AGENT_ORIENTATION_ONBOARDING_HARDENING_IDENTITY_FROZEN_PUBLICATION_STANDING_EXTERNAL'; t16['release_enforced']=True
t16['predecessor_protected_registry']={'turn':'T15','commitment':t15['registry_commitment'],'disposition':t15.get('claim_disposition')}
extra={
 'construction/release_r178/R178-HARDENING-RECEIPT.json','construction/release_r178/PROTECTED-SURFACE-REGISTRY.json','construction/release_r178/build_model_continuation.py','construction/release_r178/build_hardening_receipt.py','construction/release_r178/build_sync_registry.py','construction/release_r178/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json','construction/release_r178/MODEL/COMPILED/GOML-DOMAIN-MODEL.json','construction/release_r178/MODEL/COMPILED/GSOL-TRANSITION-MODEL.json','construction/release_r178/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json','construction/release_r178/README.md',
 'ugk/orientation.py','ugk/cgp/srsa.py','ugk/cli.py','ugk/self_description.py','ugk/__init__.py','ugk/adr.py','ugk/conformance/orientation_surface_gate.py','ugk/conformance/health_surface_gate.py','ugk/conformance/pedagogical_acceptance_gate.py','ugk/conformance/run_gates_batch.py',
 'README.md','readme_gen.py','SKILL.md','GLOSSARY.json','GLOSSARY.md','IMPLEMENTATION_CODEX.md','docs/CAPABILITY_REGISTER.md','docs/DOCUMENT_REGISTRY.json','docs/index.md','RELEASE.txt','ugk/codex/CODEX.md','ugk/codex/CODEX_HASH.txt',
 'construction/pedagogy_publish_closure/PARENT-PEDAGOGY-REBIND-REGISTRY.json','construction/composition_sync/PROTECTED-SURFACE-REGISTRY.json','construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json',
 'tools/capability_projection_gen.py','tools/pedagogy_projection_gen.py','tools/release/release_emission_selftest.py','tools/release/mint_release.sh','tools/adversarial/release_sync_gate.py','tools/adversarial/model_realization_sync.py','tools/adversarial/r178_hardening_sync.py',
 'tools/grbsa/r178_successor_surface.py','tools/grbsa/r178_observed_diff.py','tools/grbsa/r178_successor_continuity_gate.py','tools/grbsa/r178_proof_b_receipt.py','tools/grbsa/r178_proof_b_receipt_gate.py','tools/grbsa/continuity_surfaces.json','tools/grbsa/successor_continuity_freeze_gate.py','tools/grbsa/external_proof_b_receipt.py','tools/grbsa/external_proof_b_receipt_gate.py'
}
t16dir=ROOT/'construction/adversarial_grade/T16'; t16dir.mkdir(parents=True,exist_ok=True)
(t16dir/'README.md').write_text('# T16 — UGK v0.2.0 / r178 agent-orientation and onboarding hardening\n\nCarries immutable T15/r177 forward. Frame stationary: law, schema, LEGEND and Amendment-31 head remain unchanged. Adds zero-authority cold-boot orientation, diagnostic CLI hardening, SRSA prose synchronization, external publication-standing presentation, current release-emission selftest semantics, and direct r177->r178 behavioral continuity/mint evidence.\n')
extra.add('construction/adversarial_grade/T16/README.md')
for b in t16['bindings']:
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02','AG-ENV-01'}:
        b['surfaces']=sorted(set(b.get('surfaces',[]))|extra)
reverse={}
for b in t16['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
missing=[r for r in reverse if not (ROOT/r).is_file()]
if missing: raise SystemExit('T16 missing '+repr(missing[:20]))
t16['protected_surface_sha256']={r:sha(r) for r in sorted(reverse)}; t16['registry_commitment']=hashlib.sha256(canon({k:v for k,v in t16.items() if k!='registry_commitment'})).hexdigest()
(t16dir/'PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(t16,indent=2,sort_keys=True)+'\n')
print(json.dumps({'pedagogy':ped['commitment'],'composition':comp['commitment'],'publish':pub['commitment'],'r178':r178['commitment'],'r178_model':model['commitment'],'intent_paths':len(intent),'t15_preserved':t15['registry_commitment'],'t16':t16['registry_commitment'],'t16_surfaces':len(reverse)},indent=2))
