#!/usr/bin/env python3
"""Build T12 current-frame protection + COMP-31 model/realization correspondence registry."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
def sha(rel): return hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dcommit(domain,v): return hashlib.sha256(domain.encode()+b'\0'+canon(v)).hexdigest()
# Re-bind the still-valid 12 PED-31 parent obligations to the current A31 frame without rewriting
# the historical T11 builder or parent model package.
ped_ceir=json.load(open(ROOT/'construction/pedagogy_sync/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json'))
ped_M={
'PED-31-01':['ugk/invariants.py','ugk/adr.py','ugk/amendment_ledger.json','construction/pedagogy_sync/AMENDMENT-31-ADMISSION.json'],
'PED-31-02':['ugk/self_description.py','ugk/conformance/self_description_congruence_gate.py','tools/capability_projection_gen.py','docs/CAPABILITY_REGISTER.md'],
'PED-31-03':['docs_index_gen.py','docs/DOCUMENT_REGISTRY.json','docs/index.md','docs/provenance/CAPABILITY_REGISTER-v0.1.0.md'],
'PED-31-04':['README.md','SKILL.md','readme_gen.py','docs_index_gen.py','tools/capability_projection_gen.py','ugk/self_description.py'],
'PED-31-05':['ugk/cli.py','ugk/self_description.py','ugk/projections/explain.py','ugk/conformance/self_description_congruence_gate.py'],
'PED-31-06':['ugk/projections/explain.py','ugk/conformance/projection_soundness_gate.py','construction/cgproj/phase2_execution_removability_gate.py','ugk/invariants.py'],
'PED-31-07':['ugk/scale/__init__.py','ugk/self_description.py','ugk/conformance/self_description_congruence_gate.py'],
'PED-31-08':['ugk/self_description.py','ugk/cgp/runner/headless.py','ugk/cgp/ctr/__init__.py','ugk/cgp/esr/registry.py','ugk/core/esa.py','ugk/core/srsa.py','ugk/joint_admission/adjudicator.py','ugk/legitimacy/policy.py','ugk/assurance/asr.py','ugk/integrity','ugk/transport'],
'PED-31-09':['ugk/invariants.py','ugk/core/srsa.py','ugk/conformance/srsa_vector_gate.py'],
'PED-31-10':['ugk/core/srsa.py','ugk/conformance/srsa_vector_gate.py','ugk/invariants.py'],
'PED-31-11':['ugk/self_description.py','ugk/cli.py','ugk/conformance/self_description_congruence_gate.py'],
'PED-31-12':['README.md','readme_gen.py','SKILL.md','docs/CAPABILITY_REGISTER.md'],
}
ped_bind=[]
for o in ped_ceir['correspondence_obligations']:
    rels=[]
    for r in ped_M[o['obligation_id']]:
        q=ROOT/r
        if q.is_dir(): rels.extend(x.relative_to(ROOT).as_posix() for x in sorted(q.rglob('*.py')) if '__pycache__' not in x.parts)
        elif q.is_file(): rels.append(r)
    rels=sorted(set(rels)); ped_bind.append({'obligation_id':o['obligation_id'],'description':o['description'],'status':'EXACT_BOUND_CURRENT_FRAME','surfaces':[{'path':r,'sha256':sha(r)} for r in rels]})
from ugk.storage.store import EXPECTED_SCHEMA_HASH
from ugk.storage.binding import LEGEND_HASH
from ugk.invariants import INVARIANT_REGISTRY
_current_ledger=json.load(open(ROOT/'ugk/amendment_ledger.json'))
ped_reg={'schema':'ugk.pedagogy-sync.protected-surface-registry.v1','status':'ACTIVE_FRAME_EXACT_BOUND','active_law_hash':sha('ugk/invariants.py'),'active_schema_hash':EXPECTED_SCHEMA_HASH,'active_legend_hash':LEGEND_HASH,'active_amendment_head':_current_ledger[-1]['amendment_hash'],'active_invariant_count':len(INVARIANT_REGISTRY),'compiled_obligations_commitment':ped_ceir['commitment'],'obligation_count':len(ped_bind),'bindings':ped_bind,'release_enforced':True,'claim_boundary':'Self-description/capability projections have zero authority effect; discoverable != authorized; dormant/derived statuses are preserved; COMP-S-01 extends the active frame without invalidating PED-31 obligations.'}
ped_reg['commitment']=dcommit('UGK.PEDAGOGY_SYNC.PROTECTED_SURFACE_REGISTRY.v1',{k:v for k,v in ped_reg.items() if k!='commitment'})
(ROOT/'construction/pedagogy_sync/PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(ped_reg,indent=2,sort_keys=True)+'\n')

# T12 carries T11 protected semantics forward without rewriting T11 construction history.
t11=json.load(open(ROOT/'construction/adversarial_grade/T11/PROTECTED-SURFACE-REGISTRY.json'))
t12={k:v for k,v in t11.items() if k!='registry_commitment'}
t12['schema']='ugk.adversarial-grade.protected-surface-registry.v11'
t12['baseline_turn']='T12'; t12['baseline_release']='UNASSIGNED'; t12['baseline_version']='0.2.0'
t12['authorization_ref']='construction/composition_sync/AMENDMENT-31-ADMISSION.json'
t12['claim_disposition']='AMENDMENT_31_COMPOSITION_ENVIRONMENT_PEDAGOGY_SYNC_ESTABLISHED_RELEASE_IDENTITY_UNASSIGNED'
t12['release_enforced']=True
new_global=[
 'ugk/invariants.py','ugk/adr.py','ugk/amendment_ledger.json','ugk/self_description.py','ugk/cli.py',
 'ugk/conformance/run_gates_batch.py','ugk/conformance/self_description_congruence_gate.py','ugk/conformance/compositional_orchestration_gate.py',
 'ugk/orchestration/__init__.py','ugk/orchestration/canonical.py','ugk/orchestration/environment.py','ugk/orchestration/policy.py','ugk/orchestration/work.py','ugk/orchestration/provider.py','ugk/orchestration/deep_plan.py',
 'tools/verify_deep.py','tools/verify_deep_bundle.py','verify_deep.sh','RELEASE.txt','README.md','SKILL.md','docs/CAPABILITY_REGISTER.md','docs/DOCUMENT_REGISTRY.json','docs/index.md','readme_gen.py','docs_index_gen.py','tools/capability_projection_gen.py',
 'tools/adversarial/release_sync_gate.py','tools/adversarial/model_realization_sync.py','tools/adversarial/pedagogy_sync.py','tools/adversarial/composition_sync.py',
 'construction/composition_sync/AMENDMENT-31-ADMISSION.json','construction/composition_sync/build_model_continuation.py','construction/composition_sync/build_sync_registries.py',
 'construction/composition_sync/MODEL/COMPOSITION-MODEL-REQUEST.json','construction/composition_sync/MODEL/COMPILE.log',
 'construction/composition_sync/MODEL/COMPILED/GOML-DOMAIN-MODEL.json','construction/composition_sync/MODEL/COMPILED/GSOL-TRANSITION-MODEL.json','construction/composition_sync/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json','construction/composition_sync/MODEL/COMPILED/MCIR-PROFILE-CONFIGURATION.json','construction/composition_sync/MODEL/COMPILED/GOORRT-FINDING.json','construction/composition_sync/MODEL/COMPILED/GOVERNED-MODEL-CANDIDATE.json','construction/composition_sync/MODEL/COMPILED/CGSOS-CONSTITUTIONAL-ENVELOPE.json','construction/composition_sync/MODEL/COMPILED/MODEL-CORRESPONDENCE-VERDICT.json','construction/composition_sync/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json','construction/composition_sync/MODEL/COMPILED/SUBJECT-EVIDENCE-LEDGER.json'
]
for b in t12['bindings']:
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02','AG-ENV-01'}:
        b['surfaces']=sorted(set(b.get('surfaces',[]))|set(new_global))
reverse={}
for b in t12['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
missing=[r for r in reverse if not (ROOT/r).is_file()]
if missing: raise SystemExit('T12 missing '+repr(missing[:12]))
t12['protected_surface_sha256']={r:sha(r) for r in sorted(reverse)}
t12['registry_commitment']=hashlib.sha256(canon({k:v for k,v in t12.items() if k!='registry_commitment'})).hexdigest()
out=ROOT/'construction/adversarial_grade/T12'; out.mkdir(parents=True,exist_ok=True)
(out/'README.md').write_text('# T12 — Amendment 31 compositional Scale/Environment protected surfaces\n\nCarries T11 adversarial and pedagogy protection forward onto the unreleased COMP-S-01 environment-aware orchestration frame. T11 remains construction history. Release identity remains UNASSIGNED.\n')
(out/'PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(t12,indent=2,sort_keys=True)+'\n')

ceir=json.load(open(ROOT/'construction/composition_sync/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json'))
M={
'COMP-31-01':['ugk/invariants.py','ugk/adr.py','ugk/amendment_ledger.json','construction/composition_sync/AMENDMENT-31-ADMISSION.json'],
'COMP-31-02':['ugk/orchestration/work.py','ugk/orchestration/deep_plan.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-03':['ugk/orchestration/environment.py','ugk/cli.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-04':['ugk/orchestration/environment.py','ugk/cli.py','ugk/self_description.py'],
'COMP-31-05':['ugk/orchestration/environment.py','ugk/orchestration/policy.py','ugk/orchestration/work.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-06':['ugk/orchestration/policy.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-07':['ugk/orchestration/work.py','ugk/orchestration/provider.py','tools/verify_deep.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-08':['ugk/orchestration/provider.py','ugk/orchestration/work.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-09':['ugk/orchestration/work.py','ugk/orchestration/provider.py'],
'COMP-31-10':['ugk/orchestration/work.py','tools/verify_deep_bundle.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-11':['tools/verify_deep.py','verify_deep.sh','ugk/orchestration/deep_plan.py'],
'COMP-31-12':['ugk/orchestration/provider.py','ugk/orchestration/__init__.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-13':['ugk/scale/__init__.py','ugk/self_description.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-14':['ugk/self_description.py','ugk/cli.py','README.md','SKILL.md','docs/CAPABILITY_REGISTER.md','ugk/conformance/self_description_congruence_gate.py'],
'COMP-31-15':['ugk/orchestration/work.py','ugk/orchestration/provider.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-16':['ugk/orchestration/canonical.py','ugk/orchestration/work.py','ugk/orchestration/provider.py','ugk/orchestration/policy.py','ugk/orchestration/environment.py','ugk/orchestration/deep_plan.py'],
'COMP-31-17':['tools/grbsa/proof_model_b.py','tools/grbsa/continuity_surfaces.json','tools/grbsa/successor_continuity_freeze_gate.py','tools/grbsa/external_proof_b_receipt.py','tools/grbsa/external_proof_b_receipt_gate.py','construction/release_freeze_r177/R177-F2-GEN4-ORDERED-AMENDMENT-CHAIN-CORRECTION-RECEIPT.json'],
}
bind=[]
for o in ceir['correspondence_obligations']:
    rels=sorted(set(M[o['obligation_id']]))
    for rel in rels:
        if not (ROOT/rel).is_file(): raise SystemExit('COMP missing '+rel)
    bind.append({'obligation_id':o['obligation_id'],'description':o['description'],'status':'EXACT_BOUND_CURRENT_FRAME','surfaces':[{'path':r,'sha256':sha(r)} for r in rels]})
from ugk.storage.store import EXPECTED_SCHEMA_HASH
from ugk.storage.binding import LEGEND_HASH
from ugk.invariants import INVARIANT_REGISTRY
ledger=json.load(open(ROOT/'ugk/amendment_ledger.json'))
reg={'schema':'ugk.composition-sync.protected-surface-registry.v1','status':'ACTIVE_FRAME_EXACT_BOUND','active_law_hash':sha('ugk/invariants.py'),'active_schema_hash':EXPECTED_SCHEMA_HASH,'active_legend_hash':LEGEND_HASH,'active_amendment_head':ledger[-1]['amendment_hash'],'active_invariant_count':len(INVARIANT_REGISTRY),'compiled_obligations_commitment':ceir['commitment'],'model_package_commitment':json.load(open(ROOT/'construction/composition_sync/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json'))['commitment'],'obligation_count':len(bind),'bindings':bind,'release_enforced':True,'claim_boundary':'COMP-S-01 preserves semantics under decomposition; environment/profile/provider effects are zero-authority; ugk.scale remains dormant.'}
reg['commitment']=dcommit('UGK.COMPOSITION_SYNC.PROTECTED_SURFACE_REGISTRY.v1',{k:v for k,v in reg.items() if k!='commitment'})
(ROOT/'construction/composition_sync/PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(reg,indent=2,sort_keys=True)+'\n')
print(json.dumps({'t12_surfaces':len(t12['protected_surface_sha256']),'t12_commitment':t12['registry_commitment'],'comp_obligations':len(bind),'comp_commitment':reg['commitment']},indent=2))
