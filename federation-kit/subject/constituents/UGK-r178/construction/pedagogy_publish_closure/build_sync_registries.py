#!/usr/bin/env python3
"""Build current-frame composition/pedagogy publish registries and T13 without rewriting T12 history."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
def sha(rel): return hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
def canon(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def dc(domain,v): return hashlib.sha256(domain.encode()+b'\0'+canon(v)).hexdigest()
def bind(ceir_path,mapping):
    ceir=json.load(open(ROOT/ceir_path)); out=[]
    for o in ceir['correspondence_obligations']:
        oid=o['obligation_id']; rels=[]
        for r in mapping[oid]:
            q=ROOT/r
            if q.is_dir(): rels.extend(x.relative_to(ROOT).as_posix() for x in sorted(q.rglob('*.py')) if '__pycache__' not in x.parts)
            elif q.is_file(): rels.append(r)
            else: raise SystemExit('missing surface '+r)
        rels=sorted(set(rels)); out.append({'obligation_id':oid,'description':o['description'],'status':'EXACT_BOUND_CURRENT_FRAME','surfaces':[{'path':r,'sha256':sha(r)} for r in rels]})
    return ceir,out
from ugk.storage.store import EXPECTED_SCHEMA_HASH
from ugk.storage.binding import LEGEND_HASH
from ugk.invariants import INVARIANT_REGISTRY
ledger=json.load(open(ROOT/'ugk/amendment_ledger.json')); law=sha('ugk/invariants.py'); head=ledger[-1]['amendment_hash']
# Re-bind the original 12 PED-31 obligations to the current frame without altering historical model bytes.
ped_M={
'PED-31-01':['ugk/invariants.py','ugk/adr.py','ugk/amendment_ledger.json','construction/pedagogy_publish_closure/AMENDMENT-31-ADMISSION.json'],
'PED-31-02':['ugk/self_description.py','ugk/conformance/self_description_congruence_gate.py','tools/capability_projection_gen.py','docs/CAPABILITY_REGISTER.md'],
'PED-31-03':['docs_index_gen.py','docs/DOCUMENT_REGISTRY.json','docs/index.md','docs/provenance/CAPABILITY_REGISTER-v0.1.0.md'],
'PED-31-04':['README.md','SKILL.md','readme_gen.py','docs_index_gen.py','tools/capability_projection_gen.py','ugk/self_description.py'],
'PED-31-05':['ugk/cli.py','ugk/self_description.py','ugk/projections/explain.py','ugk/conformance/self_description_congruence_gate.py'],
'PED-31-06':['ugk/projections/explain.py','ugk/conformance/projection_soundness_gate.py','construction/cgproj/phase2_execution_removability_gate.py','construction/cgproj/execution_jurisdiction.py','ugk/invariants.py'],
'PED-31-07':['ugk/scale/__init__.py','ugk/self_description.py','ugk/conformance/self_description_congruence_gate.py'],
'PED-31-08':['ugk/self_description.py','ugk/cgp/runner/headless.py','ugk/cgp/ctr/__init__.py','ugk/cgp/esr/registry.py','ugk/core/esa.py','ugk/core/srsa.py','ugk/joint_admission/adjudicator.py','ugk/legitimacy/policy.py','ugk/assurance/asr.py','ugk/integrity','ugk/transport'],
'PED-31-09':['ugk/invariants.py','ugk/core/srsa.py','ugk/conformance/srsa_vector_gate.py'],
'PED-31-10':['ugk/core/srsa.py','ugk/conformance/srsa_vector_gate.py','ugk/invariants.py'],
'PED-31-11':['ugk/self_description.py','ugk/cli.py','ugk/conformance/self_description_congruence_gate.py'],
'PED-31-12':['README.md','readme_gen.py','SKILL.md','docs/CAPABILITY_REGISTER.md'],}
ped_ceir,ped_bind=bind('construction/pedagogy_sync/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json',ped_M)
ped={'schema':'ugk.pedagogy-sync.current-frame-rebind.v2','status':'ACTIVE_FRAME_EXACT_BOUND','active_law_hash':law,'active_schema_hash':EXPECTED_SCHEMA_HASH,'active_legend_hash':LEGEND_HASH,'active_amendment_head':head,'active_invariant_count':len(INVARIANT_REGISTRY),'compiled_obligations_commitment':ped_ceir['commitment'],'obligation_count':len(ped_bind),'bindings':ped_bind,'release_enforced':True,'claim_boundary':'Historical PED model retained; obligations re-bound to current A31 v3 frame. Projection discovery remains zero-authority.'}
ped['commitment']=dc('UGK.PEDAGOGY_SYNC.CURRENT_FRAME_REBIND.v2',{k:v for k,v in ped.items() if k!='commitment'})
(ROOT/'construction/pedagogy_publish_closure/PARENT-PEDAGOGY-REBIND-REGISTRY.json').write_text(json.dumps(ped,indent=2,sort_keys=True)+'\n')
# Composition registry, strengthened under same 15 obligations.
comp_M={
'COMP-31-01':['ugk/invariants.py','ugk/adr.py','ugk/amendment_ledger.json','construction/pedagogy_publish_closure/AMENDMENT-31-ADMISSION.json'],
'COMP-31-02':['ugk/orchestration/work.py','ugk/orchestration/deep_plan.py','ugk/conformance/compositional_orchestration_gate.py','construction/cgproj/deep_component.py'],
'COMP-31-03':['ugk/orchestration/environment.py','ugk/cli.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-04':['ugk/orchestration/environment.py','ugk/cli.py','ugk/self_description.py'],
'COMP-31-05':['ugk/orchestration/environment.py','ugk/orchestration/policy.py','ugk/orchestration/work.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-06':['ugk/orchestration/policy.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-07':['ugk/orchestration/work.py','ugk/orchestration/provider.py','tools/verify_deep.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-08':['ugk/orchestration/provider.py','ugk/orchestration/work.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-09':['ugk/orchestration/work.py','ugk/orchestration/provider.py'],
'COMP-31-10':['ugk/orchestration/work.py','tools/verify_deep_bundle.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-11':['tools/verify_deep.py','verify_deep.sh','ugk/orchestration/deep_plan.py','construction/cgproj/deep_component.py','construction/cgproj/execution_jurisdiction.py','ugk/adr.py'],
'COMP-31-12':['ugk/orchestration/provider.py','ugk/orchestration/__init__.py','ugk/conformance/compositional_orchestration_gate.py','ugk/conformance/readonly_invariant_gate.py'],
'COMP-31-13':['ugk/scale/__init__.py','ugk/self_description.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-14':['ugk/self_description.py','ugk/cli.py','README.md','SKILL.md','docs/CAPABILITY_REGISTER.md','ugk/conformance/self_description_congruence_gate.py'],
'COMP-31-15':['ugk/orchestration/work.py','ugk/orchestration/provider.py','ugk/orchestration/policy.py','ugk/orchestration/environment.py','ugk/orchestration/deep_plan.py','construction/cgproj/deep_component.py','ugk/conformance/readonly_invariant_gate.py','ugk/conformance/compositional_orchestration_gate.py'],
'COMP-31-16':['ugk/orchestration/canonical.py','ugk/orchestration/work.py','ugk/orchestration/provider.py','ugk/orchestration/policy.py','ugk/orchestration/environment.py','ugk/orchestration/deep_plan.py'],
'COMP-31-17':['tools/grbsa/proof_model_b.py','tools/grbsa/continuity_surfaces.json','tools/grbsa/successor_continuity_freeze_gate.py','tools/grbsa/external_proof_b_receipt.py','tools/grbsa/external_proof_b_receipt_gate.py','construction/release_freeze_r177/R177-F2-GEN4-ORDERED-AMENDMENT-CHAIN-CORRECTION-RECEIPT.json'],}
comp_ceir,comp_bind=bind('construction/composition_sync/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json',comp_M)
comp={'schema':'ugk.composition-sync.protected-surface-registry.v2','status':'ACTIVE_FRAME_EXACT_BOUND','active_law_hash':law,'active_schema_hash':EXPECTED_SCHEMA_HASH,'active_legend_hash':LEGEND_HASH,'active_amendment_head':head,'active_invariant_count':len(INVARIANT_REGISTRY),'compiled_obligations_commitment':comp_ceir['commitment'],'model_package_commitment':json.load(open(ROOT/'construction/composition_sync/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json'))['commitment'],'obligation_count':len(comp_bind),'bindings':comp_bind,'release_enforced':True,'claim_boundary':'COMP-S-01 preserves semantics across bounded invocation quanta, unknown process custody and recursive decomposition; ugk.scale remains dormant.'}
comp['commitment']=dc('UGK.COMPOSITION_SYNC.PROTECTED_SURFACE_REGISTRY.v2',{k:v for k,v in comp.items() if k!='commitment'})
(ROOT/'construction/composition_sync/PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(comp,indent=2,sort_keys=True)+'\n')
# Publish pedagogy registry.
pub_M={
'PUBPED-31-01':['ugk/self_description.py','tools/pedagogy_projection_gen.py','ugk/conformance/pedagogical_acceptance_gate.py'],
'PUBPED-31-02':['ugk/self_description.py','ugk/cli.py','ugk/conformance/constitution_surface_gate.py','ugk/conformance/self_description_congruence_gate.py','ugk/conformance/pedagogical_acceptance_gate.py'],
'PUBPED-31-03':['GLOSSARY.json','GLOSSARY.md','glossary_gen.py','ugk/conformance/glossary_freshness_gate.py'],
'PUBPED-31-04':['IMPLEMENTATION_CODEX.md','tools/pedagogy_projection_gen.py','ugk/conformance/implementation_codex_freshness_gate.py'],
'PUBPED-31-05':['INVARIANT_TAXONOMY.json','INVARIANT_TAXONOMY.md','invariant_taxonomy_gen.py','ugk/conformance/invariant_taxonomy_gate.py'],
'PUBPED-31-06':['README.md','readme_gen.py','ugk/conformance/readme_freshness_gate.py'],
'PUBPED-31-07':['ugk/cli.py','ugk/charter.py','ugk/conformance/pedagogical_acceptance_gate.py'],
'PUBPED-31-08':['examples/basic/chartered_session.py','README.md','ugk/conformance/pedagogical_acceptance_gate.py'],
'PUBPED-31-09':['ugk/conformance/pedagogical_acceptance_gate.py','ugk/conformance/run_gates_batch.py'],
'PUBPED-31-10':['SKILL.md','docs/CAPABILITY_REGISTER.md','tools/capability_projection_gen.py','ugk/self_description.py'],
'PUBPED-31-11':['construction/pedagogy_publish_closure/build_model_continuation.py','construction/pedagogy_publish_closure/MODEL'],
'PUBPED-31-12':['construction/pedagogy_publish_closure/build_sync_registries.py','tools/adversarial/release_sync_gate.py','construction/adversarial_grade/T13/README.md'],
'PUBPED-31-13':['tools/grbsa/continuity_surfaces.json','tools/grbsa/successor_continuity_freeze_gate.py','construction/legitimacy/ACTIVATION/ADMISSION/ACTIVATION-CONTINUITY-DECLARATION.json','construction/pedagogy_publish_closure/AMENDMENT-31-ADMISSION.json','RELEASE.txt'],
'PUBPED-31-14':['tools/grbsa/observed_successor_diff.py','tools/grbsa/derive_successor_surface.py','tools/grbsa/external_proof_b_receipt.py','tools/grbsa/external_proof_b_receipt_gate.py','tools/grbsa/proof_model_b.py','tools/grbsa/PROOF_MODEL_B.md','tools/release/mint_release.sh','tools/grbsa/continuity_surfaces.json','construction/release_freeze_r177/R177-F2-GEN4-ORDERED-AMENDMENT-CHAIN-CORRECTION-RECEIPT.json'],}
# T13 README must exist before binding PUBPED-31-12.
t13dir=ROOT/'construction/adversarial_grade/T13'; t13dir.mkdir(parents=True,exist_ok=True); (t13dir/'README.md').write_text('# T13 — Amendment 31 publish-pedagogy + compositional custody protected surfaces\n\nCarries T12 forward without rewriting T12 construction history. Binds A31 v3 semantic concept coverage, environment custody/quanta and recursive deep decomposition. Release identity remains UNASSIGNED.\n')
pub_ceir,pub_bind=bind('construction/pedagogy_publish_closure/MODEL/COMPILED/CEIR-REALIZATION-OBLIGATIONS.json',pub_M)
pub={'schema':'ugk.publish-pedagogy.protected-surface-registry.v1','status':'ACTIVE_FRAME_EXACT_BOUND','active_law_hash':law,'active_schema_hash':EXPECTED_SCHEMA_HASH,'active_legend_hash':LEGEND_HASH,'active_amendment_head':head,'active_invariant_count':len(INVARIANT_REGISTRY),'compiled_obligations_commitment':pub_ceir['commitment'],'model_package_commitment':json.load(open(ROOT/'construction/pedagogy_publish_closure/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json'))['commitment'],'obligation_count':len(pub_bind),'bindings':pub_bind,'release_enforced':True,'claim_boundary':'Semantic teaching coverage is exact-frame and zero-authority; publish acceptance does not mint or ratify a release.'}
pub['commitment']=dc('UGK.PUBLISH_PEDAGOGY.PROTECTED_SURFACE_REGISTRY.v1',{k:v for k,v in pub.items() if k!='commitment'})
(ROOT/'construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(pub,indent=2,sort_keys=True)+'\n')
# T13 exact carry-forward from T12. T12 bytes are read only.
t12=json.load(open(ROOT/'construction/adversarial_grade/T12/PROTECTED-SURFACE-REGISTRY.json')); t13={k:v for k,v in t12.items() if k!='registry_commitment'}
t13['schema']='ugk.adversarial-grade.protected-surface-registry.v12'; t13['baseline_turn']='T13'; t13['baseline_release']='UNASSIGNED'; t13['baseline_version']='0.2.0'; t13['authorization_ref']='construction/pedagogy_publish_closure/AMENDMENT-31-ADMISSION.json'; t13['claim_disposition']='AMENDMENT_31_V3_PUBLISH_PEDAGOGY_COMPOSITION_CUSTODY_SYNC_ESTABLISHED_RELEASE_IDENTITY_UNASSIGNED'; t13['release_enforced']=True
new_global=['ugk/invariants.py','ugk/adr.py','ugk/amendment_ledger.json','ugk/self_description.py','ugk/cli.py','ugk/conformance/run_gates_batch.py','ugk/conformance/self_description_congruence_gate.py','ugk/conformance/pedagogical_acceptance_gate.py','ugk/conformance/compositional_orchestration_gate.py','ugk/conformance/readonly_invariant_gate.py','ugk/orchestration/canonical.py','ugk/orchestration/environment.py','ugk/orchestration/policy.py','ugk/orchestration/provider.py','ugk/orchestration/deep_plan.py','construction/cgproj/deep_component.py','construction/cgproj/execution_jurisdiction.py','README.md','SKILL.md','GLOSSARY.json','GLOSSARY.md','IMPLEMENTATION_CODEX.md','INVARIANT_TAXONOMY.json','INVARIANT_TAXONOMY.md','docs/CAPABILITY_REGISTER.md','construction/composition_sync/PROTECTED-SURFACE-REGISTRY.json','construction/pedagogy_publish_closure/PARENT-PEDAGOGY-REBIND-REGISTRY.json','construction/pedagogy_publish_closure/PROTECTED-SURFACE-REGISTRY.json','construction/pedagogy_publish_closure/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json','tools/adversarial/release_sync_gate.py','tools/grbsa/continuity_surfaces.json','tools/grbsa/successor_continuity_freeze_gate.py','RELEASE.txt']
for b in t13['bindings']:
    if b['invariant_id'] in {'AG-SYNC-01','AG-SYNC-02','AG-VERIFY-01','AG-EVID-01','AG-EVID-02','AG-ENV-01'}: b['surfaces']=sorted(set(b.get('surfaces',[]))|set(new_global))
reverse={}
for b in t13['bindings']:
    for rel in b.get('surfaces',[]): reverse.setdefault(rel,set()).add(b['invariant_id'])
missing=[r for r in reverse if not (ROOT/r).is_file()]
if missing: raise SystemExit('T13 missing '+repr(missing[:12]))
t13['protected_surface_sha256']={r:sha(r) for r in sorted(reverse)}; t13['registry_commitment']=hashlib.sha256(canon({k:v for k,v in t13.items() if k!='registry_commitment'})).hexdigest(); (t13dir/'PROTECTED-SURFACE-REGISTRY.json').write_text(json.dumps(t13,indent=2,sort_keys=True)+'\n')
print(json.dumps({'ped_parent':ped['commitment'],'composition':comp['commitment'],'publish':pub['commitment'],'t13':t13['registry_commitment'],'t13_surfaces':len(t13['protected_surface_sha256'])},indent=2))
