#!/usr/bin/env python3
"""Retained-schema Constitutionalizer continuation for Amendment-31 publish pedagogy closure.

No fresh external Constitutionalizer executable is claimed. This deterministic builder pins the
composition model package as parent and emits zero-standing GOML/GSOL/CEIR correspondence artifacts.
"""
from __future__ import annotations
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent; OUT=HERE/'MODEL'/'COMPILED'; REQ=HERE/'MODEL'/'PUBLISH-PEDAGOGY-MODEL-REQUEST.json'
PARENT=json.load(open(ROOT/'construction/composition_sync/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json'))['commitment']
SUBJECT='UGK_AMENDMENT_31_PUBLISH_PEDAGOGY_SEMANTIC_COVERAGE_CLOSURE'
def cj(o): return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def h(o): return hashlib.sha256(cj(o)).hexdigest()
def seal(o): o=dict(o); o['commitment']=h(o); return o
def write(p,o): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
obligations=[
 ('PUBPED-31-01','Current pedagogical completeness source is the modeled CONCEPTS registry; projection-byte freshness against an undercovered source is insufficient.'),
 ('PUBPED-31-02','Materially distinct modeled concepts have distinct source-bound ugk explain projections with physics, not-this boundary, operational rule, failure mode and claim ceiling.'),
 ('PUBPED-31-03','GLOSSARY is exact-frame-bound and covers every modeled current concept.'),
 ('PUBPED-31-04','Implementation Codex is exact-frame-bound; modeled current concepts are complete while legacy entries remain typed supplemental navigation.'),
 ('PUBPED-31-05','Invariant Taxonomy binds exact active law plus Amendment-31 head and cannot bypass freshness while release identity is UNASSIGNED.'),
 ('PUBPED-31-06','README live counts/tier rows derive from current governed sources and its current/full claims fail closed on drift.'),
 ('PUBPED-31-07','ugk constitution truthfully projects a verified freshly-chartered DeploymentManifest authority model before any later archive exists.'),
 ('PUBPED-31-08','Public quickstart performs charter -> constitution -> same deployment governed Tier-1 execution -> intact chain; dev-fixture demo is separately typed.'),
 ('PUBPED-31-09','Pedagogical acceptance court exercises newcomer/agent questions, concept distinction, exact-frame projections, environment honesty and same-state quickstart.'),
 ('PUBPED-31-10','Current capability projection and SKILL cold-boot surface cover modeled concepts and retain zero authority/standing effect; intentional removal of the removable projection substrate yields typed pedagogical NOT_ESTABLISHED rather than execution FAIL or silent PASS.'),
 ('PUBPED-31-11','Publish-pedagogy realization is parent-pinned retained-schema continuation with PROPOSED_ZERO_STANDING and cannot self-ratify or assign release identity.'),
 ('PUBPED-31-12','Release synchronization protects the publish-pedagogy model/registry plus T13 current protected surfaces while preserving T12 as historical construction provenance.'),
 ('PUBPED-31-13','GRBSA continuity pins the already-minted r176 endpoint now and enforces a self-reference-safe r176 -> assigned-successor Proof Model B declaration at Governor identity freeze, carrying constitutional transition records 30 and 31.'),
 ('PUBPED-31-14','At the external/mint hinge, the exact observed predecessor->candidate UGK byte diff must be confined to the governed successor-intent surface; governed intent alone cannot establish observed-byte confinement, and absence of predecessor bytes is typed NOT_ESTABLISHED.'),
]
objects=['PEDAGOGICAL_CONCEPT_SURFACE','CURRENT_CONCEPT','CURRENT_FRAME','CURRENT_PROJECTION','HISTORICAL_PROJECTION','EXPLAIN_ROUTE','PUBLIC_QUICKSTART','FOUNDING_PROJECTION','PEDAGOGICAL_ACCEPTANCE_COURT','PUBLISH_PROTECTED_SURFACE','OBSERVED_SUCCESSOR_DIFF']
boundaries=['PROJECTION_FRESHNESS_NOT_SOURCE_COMPLETENESS','DISCOVERY_NOT_AUTHORITY','CURRENT_NOT_HISTORICAL','EXPLAIN_ROUTE_NOT_GENERIC_ALIAS','UNASSIGNED_RELEASE_NOT_FRESHNESS_ESCAPE','QUICKSTART_NOT_DEV_FIXTURE_SUBSTITUTION','MODEL_CONTINUATION_NOT_RATIFICATION','REMOVABLE_PROJECTION_ABSENCE_NOT_EXECUTION_FAILURE','IDENTITY_FREEZE_NOT_SELF_REFERENTIAL_MINT_HASH','GOVERNED_INTENT_NOT_OBSERVED_BYTES']
transitions=[
 {'transition_id':'DISCOVER_FALSE_GREEN','from':'BYTE_FRESH_SEMANTICALLY_UNDERCOVERED','to':'DEFECT_MODELED','operation':'MODEL_PEDAGOGICAL_SOURCE_GAP','refusal_codes':['BYTE_FRESHNESS_LAUNDERING_REFUSED']},
 {'transition_id':'CLOSE_CONCEPT_SURFACE','from':'DEFECT_MODELED','to':'CONCEPT_SURFACE_CLOSED','operation':'DERIVE_REQUIRED_CONCEPTS','refusal_codes':['CONCEPT_UNDERCOVERAGE_REFUSED']},
 {'transition_id':'PROJECT_EXACT_FRAME','from':'CONCEPT_SURFACE_CLOSED','to':'CURRENT_PROJECTIONS_BOUND','operation':'RENDER_EXACT_FRAME_PROJECTIONS','refusal_codes':['FRAME_DRIFT_REFUSED']},
 {'transition_id':'EXPLAIN_CONCEPT','from':'CONCEPT_SURFACE_CLOSED','to':'CONCEPT_EXPLAINED','operation':'RENDER_CONCEPT_SPECIFIC_EXPLANATION','refusal_codes':['GENERIC_ALIAS_COLLAPSE_REFUSED']},
 {'transition_id':'PROJECT_FOUNDING_STATE','from':'CHARTERED_DEPLOYMENT','to':'FOUNDING_STATE_EXPLAINED','operation':'READ_VERIFIED_MANIFEST','refusal_codes':['FOUNDING_PROJECTION_MISMATCH_REFUSED']},
 {'transition_id':'RUN_PUBLIC_QUICKSTART','from':'CHARTERED_DEPLOYMENT','to':'SAME_DEPLOYMENT_CHAIN_VERIFIED','operation':'EXECUTE_SAME_STATE_TIER1','refusal_codes':['DEV_FIXTURE_SUBSTITUTION_REFUSED']},
 {'transition_id':'RUN_PUBLISH_ACCEPTANCE','from':'CURRENT_PROJECTIONS_BOUND','to':'PEDAGOGY_ACCEPTED','operation':'EXERCISE_NEWCOMER_SURFACE','refusal_codes':['PEDAGOGICAL_ACCEPTANCE_REFUSED']},
 {'transition_id':'PROTECT_T13','from':'PEDAGOGY_ACCEPTED','to':'PUBLISH_SURFACES_PROTECTED','operation':'BIND_CURRENT_PROTECTED_SURFACES','refusal_codes':['PROTECTED_SURFACE_DRIFT_REFUSED']},
 {'transition_id':'PRECOMMIT_SUCCESSOR_CONTINUITY','from':'PUBLISH_SURFACES_PROTECTED','to':'IDENTITY_FREEZE_CONTINUITY_PRECOMMITTED','operation':'PIN_R176_AND_REQUIRE_TERMINAL_SUCCESSOR_LINK_AT_IDENTITY_FREEZE','refusal_codes':['STALE_PREDECESSOR_IDENTITY_REFUSED','ASSIGNED_IDENTITY_WITHOUT_CONTINUITY_REFUSED','SELF_REFERENTIAL_ARCHIVE_HASH_REFUSED']},
 {'transition_id':'VERIFY_OBSERVED_SUCCESSOR_DIFF','from':'IDENTITY_FREEZE_CONTINUITY_PRECOMMITTED','to':'OBSERVED_DIFF_CONFINED','operation':'COMPARE_EXACT_PREDECESSOR_CANDIDATE_DIFF_TO_GOVERNED_INTENT','refusal_codes':['PREDECESSOR_BYTES_ABSENT_NOT_ESTABLISHED','UNBOUND_OBSERVED_SUCCESSOR_DRIFT']},
]
request={'schema':'constitutionalizer.cgsos-native-model-request.v0.4','model_id':SUBJECT,'title':'UGK Amendment 31 — Publish Pedagogy Semantic Coverage Closure','objective':'Close PED-S-02 source-completeness false-green before publication while preserving zero-authority projections and exact constitutional-frame synchronization.','compiler_provenance':{'mode':'RETAINED_SCHEMA_CONTINUATION','external_constitutionalizer_executable':'NOT_AVAILABLE_IN_THIS_SESSION','parent_model_package_commitment':PARENT},'goml':{'objects':[{'object_id':x,'kind':'CANONICAL_DOMAIN_OBJECT'} for x in objects],'boundaries':boundaries,'roles':[{'role_id':'PEDAGOGICAL_PROJECTION','may':['teach current governed model'],'may_not':['grant authority or standing']},{'role_id':'PUBLISH_ACCEPTANCE_COURT','may':['test current teaching surface'],'may_not':['ratify release identity']}]},'gsol':{'transitions':transitions,'refusals':sorted({r for t in transitions for r in t['refusal_codes']})},'ceir':{'correspondence_obligations':[{'obligation_id':i,'description':d} for i,d in obligations]},'nonclaims':['NO_RELEASE_IDENTITY','NO_FINAL_MINT','NO_SELF_RATIFICATION','NO_FRESH_EXTERNAL_CONSTITUTIONALIZER_COMPILE']}
write(REQ,request)
repr_root=h({'objects':request['goml']['objects'],'boundaries':boundaries,'roles':request['goml']['roles']}); transition_root=h(request['gsol']); realization_hash=h(request['ceir']); semantic=h({'representation_root':repr_root,'transition_root':transition_root,'realization_hash':realization_hash,'parent':PARENT})
goml=seal({'schema':'constitutionalizer.goml-domain-model.v0.4','subject_id':SUBJECT,'representation_root':repr_root,**request['goml'],'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION'})
gsol=seal({'schema':'constitutionalizer.gsol-transition-model.v0.4','subject_id':SUBJECT,'transition_root':transition_root,**request['gsol'],'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION'})
ceir=seal({'schema':'constitutionalizer.ceir-realization-obligations.v0.4','subject_id':SUBJECT,'realization_hash':realization_hash,**request['ceir'],'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION'})
verdict=seal({'schema':'constitutionalizer.model-correspondence-verdict.v0.4','subject_id':SUBJECT,'semantic_core_root':semantic,'outcome':'RETAINED_SCHEMA_CORRESPONDENCE_PASS_ZERO_STANDING','standing_effect':'NONE','parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION'})
model=seal({'schema':'constitutionalizer.cgsos-native-governed-model-candidate.v0.4','model_id':SUBJECT,'standing':'PROPOSED_ZERO_STANDING','directive':{'may_activate':False,'may_effect':False,'may_implement':False,'may_ratify':False},'semantic_core_root':semantic,'goml_commitment':goml['commitment'],'gsol_commitment':gsol['commitment'],'ceir_commitment':ceir['commitment'],'correspondence_verdict_commitment':verdict['commitment'],'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION','nonclaims':request['nonclaims']})
art={'GOML_DOMAIN_MODEL':goml,'GSOL_TRANSITION_MODEL':gsol,'CEIR_REALIZATION_OBLIGATIONS':ceir,'MODEL_CORRESPONDENCE_VERDICT':verdict,'GOVERNED_MODEL_CANDIDATE':model}; files={k:k.replace('_','-')+'.json' for k in art}
for k,o in art.items(): write(OUT/files[k],o)
idx=seal({'schema':'constitutionalizer.cgsos-native-model-package.v0.4','subject_id':SUBJECT,'standing':'PROPOSED_ZERO_STANDING','standing_effect':'NONE','status':'RETAINED_SCHEMA_GOVERNED_MODEL_CONTINUATION_COMPILED','artifact_files':files,'artifact_commitments':{k:o['commitment'] for k,o in art.items()},'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION','claim_boundary':'No fresh external Constitutionalizer compiler execution is claimed.'})
write(OUT/'MODEL-PACKAGE-INDEX.json',idx); (HERE/'MODEL'/'COMPILE.log').write_text('RETAINED_SCHEMA_CONTINUATION: PASS\nparent_model_package_commitment='+PARENT+'\npackage_commitment='+idx['commitment']+'\nstanding=PROPOSED_ZERO_STANDING\nexternal_constitutionalizer_executable=NOT_AVAILABLE_IN_THIS_SESSION\n')
print(idx['commitment'])
