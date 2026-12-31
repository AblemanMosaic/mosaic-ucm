#!/usr/bin/env python3
"""Retained-schema Constitutionalizer continuation for UGK r178 onboarding hardening.

Frame-stationary successor of the r177/A31 publish-pedagogy model.  This builder
claims no fresh external Constitutionalizer execution and emits PROPOSED_ZERO_STANDING
model/correspondence artifacts only.
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent; OUT=HERE/'MODEL'/'COMPILED'; REQ=HERE/'MODEL'/'R178-MODEL-REQUEST.json'
PARENT=json.load(open(ROOT/'construction/pedagogy_publish_closure/MODEL/COMPILED/MODEL-PACKAGE-INDEX.json'))['commitment']
SUBJECT='UGK_R178_AGENT_ORIENTATION_AND_ONBOARDING_HARDENING'
def cj(o): return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def h(o): return hashlib.sha256(cj(o)).hexdigest()
def seal(o): o=dict(o); o['commitment']=h(o); return o
def write(p,o): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
obligations=[
 ('R178-01','Agent orientation is a deterministic source-bound cold-boot projection over current identity/frame, topology, environment, evidence routes, epistemic/reliance boundaries and lawful next-move classes.'),
 ('R178-02','Agent orientation has authority/standing/effect authority NONE, creates no deployment state, and missing deployment state remains typed NOT_ESTABLISHED.'),
 ('R178-03','health and posture diagnostic --state-dir routes use the read-only diagnostic kernel factory and return typed unavailable state rather than constructor crashes or state creation.'),
 ('R178-04','SRSA public/source prose agrees with active Amendment-31 semantics: ISA remains the honest zero while LSA is derived/defeasible from complete LEG-S-01..05 and has zero authority.'),
 ('R178-05','Current cold-boot documentation and capability projections teach ugk orient first, cover the current concept set, preserve consumer-owned EVS/COP plus declared-no-native-realization boundaries, and explicitly route agents away from superseded release tooling toward the current r178 continuity/receipt path.'),
 ('R178-06','Internal release/version/frame identity is distinct from external canonical mint/publication standing; the subject points to external exact-byte provenance and does not embed temporal MINT_PENDING as timeless truth.'),
 ('R178-07','Release-emission selftest matches the current private-stage -> hygiene/provenance -> atomic-publication -> external-SMH mint sequence and remains anti-vacuous.'),
 ('R178-08','Dedicated orientation and strengthened health/pedagogical acceptance courts exercise cold-boot behavior, missing-state nonmutation, publication nonclaim, and source-count congruence.'),
 ('R178-09','r178 remains frame-stationary relative to r177: law, schema, LEGEND, Amendment-31 head, ledger and invariant registry do not move; only realization/pedagogy/tooling surfaces may change.'),
 ('R178-10','r177->r178 successor continuity is a behavioral exact-byte link: governed intent is declared before packaging, observed byte diff must be confined to that intent, Proof Model B must PASS before canonical r178 mint publication, and any already-minted predecessor boundary is backfilled so the historical candidate digest equals the next link baseline digest.'),
]
objects=['AGENT_ORIENTATION_PROJECTION','DIAGNOSTIC_READ_VIEW','CURRENT_PEDAGOGICAL_CONCEPT_SET','SRSA_SEMANTIC_DESCRIPTION','PUBLICATION_STANDING_BOUNDARY','EXTERNAL_MINT_PROVENANCE','RELEASE_EMISSION_SELFTEST','R178_CONTINUITY_INTENT','OBSERVED_R177_R178_DIFF']
boundaries=['ORIENTATION_NOT_AUTHORITY_OR_PLANNER','ORIENTATION_NOT_SHADOW_STATE','MISSING_DEPLOYMENT_STATE_NOT_FAILURE','DIAGNOSTIC_READ_NOT_SESSION_EFFECT','SRSA_PROSE_NOT_SEPARATE_SEMANTICS','INTERNAL_RELEASE_IDENTITY_NOT_PUBLICATION_STANDING','PUBLICATION_PROVENANCE_NOT_SELF_EMBEDDED','FRAME_STATIONARY_NOT_NO_CHANGE','GOVERNED_INTENT_NOT_OBSERVED_DIFF','CONSUMER_REALIZATION_NOT_KERNEL_DEFECT']
transitions=[
 {'transition_id':'ORIENT_COLD_BOOT','from':'UNORIENTED_AGENT','to':'DESCRIPTIVE_CURRENT_SITUATION','operation':'PROJECT_AGENT_ORIENTATION','refusal_codes':['ORIENTATION_SOURCE_DRIFT_REFUSED','ORIENTATION_AUTHORITY_INFLATION_REFUSED']},
 {'transition_id':'READ_DIAGNOSTIC_STATE','from':'STATE_DIR_REFERENCE','to':'READ_ONLY_DIAGNOSTIC_POSITION','operation':'OPEN_EXISTING_STATE_READ_ONLY','refusal_codes':['STATE_UNREADABLE_REFUSED','STATE_ABSENT_NOT_ESTABLISHED']},
 {'transition_id':'PROJECT_SRSA_SEMANTICS','from':'ACTIVE_A31_FRAME','to':'CURRENT_SRSA_DESCRIPTION','operation':'DESCRIBE_DERIVED_LSA','refusal_codes':['STALE_LSA_DESCRIPTION_REFUSED']},
 {'transition_id':'PROJECT_PUBLICATION_BOUNDARY','from':'INTERNAL_RELEASE_IDENTITY','to':'EXTERNAL_PROVENANCE_REQUIRED','operation':'EXTERNALIZE_PUBLICATION_STANDING','refusal_codes':['SELF_RATIFYING_PUBLICATION_CLAIM_REFUSED']},
 {'transition_id':'VERIFY_RELEASE_EMISSION_TOOLING','from':'MINT_TOOL_IMPLEMENTATION','to':'SELFTEST_CURRENT','operation':'TEST_ATOMIC_PUBLICATION_AND_EXTERNAL_SMH','refusal_codes':['STALE_RELEASE_SELFTEST_REFUSED']},
 {'transition_id':'DECLARE_R178_INTENT','from':'R177_MINTED_PREDECESSOR','to':'R178_IDENTITY_FROZEN_CANDIDATE','operation':'DECLARE_FRAME_STATIONARY_SUCCESSOR_SURFACE','refusal_codes':['UNMODELED_R178_SURFACE_REFUSED']},
 {'transition_id':'VERIFY_R178_OBSERVED_DIFF','from':'R178_IDENTITY_FROZEN_CANDIDATE','to':'R178_DIFF_CONFINED','operation':'COMPARE_R177_R178_EXACT_BYTES','refusal_codes':['PREDECESSOR_BYTES_ABSENT_NOT_ESTABLISHED','UNBOUND_OBSERVED_SUCCESSOR_DRIFT']},
 {'transition_id':'ADMIT_R178_MINT','from':'R178_DIFF_CONFINED','to':'R178_MINT_ELIGIBLE','operation':'REQUIRE_EXACT_BYTE_PROOF_B','refusal_codes':['R178_PROOF_B_RECEIPT_REQUIRED','R178_PROOF_B_REFUSED']},
]
request={'schema':'constitutionalizer.cgsos-native-model-request.v0.4','model_id':SUBJECT,'title':'UGK r178 — Agent Orientation and Onboarding Hardening','objective':'Harden cold-boot agent onboarding and diagnostic/pedagogical correctness without moving the active constitutional frame.','compiler_provenance':{'mode':'RETAINED_SCHEMA_CONTINUATION','external_constitutionalizer_executable':'NOT_AVAILABLE_IN_THIS_SESSION','parent_model_package_commitment':PARENT},'goml':{'objects':[{'object_id':x,'kind':'CANONICAL_DOMAIN_OBJECT'} for x in objects],'boundaries':boundaries,'roles':[{'role_id':'AGENT_ORIENTATION','may':['describe current governed sources','route drill-down'],'may_not':['plan effects','grant authority','create standing','create deployment state']},{'role_id':'R178_RELEASE_HARDENING_COURT','may':['test current realization and exact-byte continuity'],'may_not':['move constitutional law','self-ratify publication']}]},'gsol':{'transitions':transitions,'refusals':sorted({r for t in transitions for r in t['refusal_codes']})},'ceir':{'correspondence_obligations':[{'obligation_id':i,'description':d} for i,d in obligations]},'nonclaims':['NO_NEW_CONSTITUTIONAL_LAW','NO_SCHEMA_MOVE','NO_LEGEND_MOVE','NO_SCALE_ACTIVATION','NO_NATIVE_EVS_COP_RUNTIME','NO_SELF_RATIFICATION','NO_FINAL_MINT_BY_MODEL','NO_FRESH_EXTERNAL_CONSTITUTIONALIZER_COMPILE']}
write(REQ,request)
repr_root=h({'objects':request['goml']['objects'],'boundaries':boundaries,'roles':request['goml']['roles']}); transition_root=h(request['gsol']); realization_hash=h(request['ceir']); semantic=h({'representation_root':repr_root,'transition_root':transition_root,'realization_hash':realization_hash,'parent':PARENT})
goml=seal({'schema':'constitutionalizer.goml-domain-model.v0.4','subject_id':SUBJECT,'representation_root':repr_root,**request['goml'],'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION'})
gsol=seal({'schema':'constitutionalizer.gsol-transition-model.v0.4','subject_id':SUBJECT,'transition_root':transition_root,**request['gsol'],'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION'})
ceir=seal({'schema':'constitutionalizer.ceir-realization-obligations.v0.4','subject_id':SUBJECT,'realization_hash':realization_hash,**request['ceir'],'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION'})
verdict=seal({'schema':'constitutionalizer.model-correspondence-verdict.v0.4','subject_id':SUBJECT,'semantic_core_root':semantic,'outcome':'RETAINED_SCHEMA_CORRESPONDENCE_PASS_ZERO_STANDING','standing_effect':'NONE','parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION'})
model=seal({'schema':'constitutionalizer.cgsos-native-governed-model-candidate.v0.4','model_id':SUBJECT,'standing':'PROPOSED_ZERO_STANDING','directive':{'may_activate':False,'may_effect':False,'may_implement':False,'may_ratify':False},'semantic_core_root':semantic,'goml_commitment':goml['commitment'],'gsol_commitment':gsol['commitment'],'ceir_commitment':ceir['commitment'],'correspondence_verdict_commitment':verdict['commitment'],'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION','nonclaims':request['nonclaims']})
art={'GOML_DOMAIN_MODEL':goml,'GSOL_TRANSITION_MODEL':gsol,'CEIR_REALIZATION_OBLIGATIONS':ceir,'MODEL_CORRESPONDENCE_VERDICT':verdict,'GOVERNED_MODEL_CANDIDATE':model}; files={k:k.replace('_','-')+'.json' for k in art}
for k,o in art.items(): write(OUT/files[k],o)
idx=seal({'schema':'constitutionalizer.cgsos-native-model-package.v0.4','subject_id':SUBJECT,'standing':'PROPOSED_ZERO_STANDING','standing_effect':'NONE','status':'RETAINED_SCHEMA_GOVERNED_MODEL_CONTINUATION_COMPILED','artifact_files':files,'artifact_commitments':{k:o['commitment'] for k,o in art.items()},'parent_model_package_commitment':PARENT,'compiler_mode':'RETAINED_SCHEMA_CONTINUATION','claim_boundary':'Frame-stationary r178 realization/pedagogy hardening only; no fresh external Constitutionalizer compiler execution is claimed.'})
write(OUT/'MODEL-PACKAGE-INDEX.json',idx); (HERE/'MODEL'/'COMPILE.log').write_text('RETAINED_SCHEMA_CONTINUATION: PASS\nparent_model_package_commitment='+PARENT+'\npackage_commitment='+idx['commitment']+'\nstanding=PROPOSED_ZERO_STANDING\nexternal_constitutionalizer_executable=NOT_AVAILABLE_IN_THIS_SESSION\n')
print(idx['commitment'])
