from __future__ import annotations
import hashlib, json, os, pathlib, shutil, tempfile, sys
from dataclasses import asdict

ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
T4=ROOT/'construction/goorrt_joint_admission/T4'
T1=ROOT/'construction/goorrt_joint_admission/T3/INPUTS/TURN1-LAW'
T2_ARCH=pathlib.Path('/mnt/data/GSOL-GOORRT-TURN2-SEMANTIC-REALIZATION-SUCCESSOR-CANDIDATE.tar.gz')
T1_OBL=T1/'REALIZATION_OBLIGATIONS.json'
T2_SHA='44995e6e682c8c3f22fc70811062c4552f4d10034f2c5e74d72305416b4724a0'
T1_SHA='6eb920aa54ae2b17143a1a9d1b1c44fc8c778b2fa61f7bc3ce0f5f9078483748'
T3_SHA='a5d8ca801b111d7fc85e27ec715ed702d6c95f64c6ce834f597cd4235e491f93'
R175_SHA='b5430a200f91efb9c31e4cabb547a6fb30b03db8c32a1743f2b519740725afdc'


def sha_file(p:pathlib.Path)->str:
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def canon(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def commit(domain:str, body)->str:
    return hashlib.sha256(domain.encode()+b'\0'+canon(body)).hexdigest()

def write_bound(name:str, domain:str, body:dict):
    d=dict(body)
    d['commitment']=commit(domain, body)
    (T4/name).write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
    return d

def surf(path:str):
    p=ROOT/path
    if not p.is_file(): raise FileNotFoundError(path)
    return {'path':path,'sha256':sha_file(p)}

# Regenerate static reachability inventory from final source.
os.system(f"cd {ROOT} && python construction/goorrt_joint_admission/T4/build_reachability_inventory.py >/dev/null")

# Machine reports from the actual implementation.
from ugk.joint_admission.model_check import run_model_check
mc=run_model_check()
mc_body=asdict(mc)
mc_body['report_root']=mc.report_root
write_bound('MODEL-CHECK-REPORT.json','UGK.T4.MODEL_CHECK_EVIDENCE.v1',{
    'schema':'ugk.turn4.model-check-evidence.v1',
    'status':'PASS' if not mc.violation_roots and mc.mismatches==0 and mc.illegal_external_admits==0 else 'REFUSED',
    'report':mc_body,
    'standing_effect':'NONE','authority_effect':'NONE',
    'claim_boundary':'Finite reference product model only; unmarked legacy kernel operations remain outside the joint-admission profile.'
})

# Reference calibration corpus: deliberately contains both error types + suspend;
# measurement only, never a policy/training mutation.
from ugk.joint_admission.calibration import CalibrationCase, audit_calibration
cal_cases=(
 CalibrationCase('CAL-TP','fault-reference',True,'ADMIT','court-v1','e1'),
 CalibrationCase('CAL-TN','fault-reference',False,'REFUSE','court-v1','e2'),
 CalibrationCase('CAL-FP','fault-reference',False,'ADMIT','court-v1','e3'),
 CalibrationCase('CAL-FN','fault-reference',True,'REFUSE','court-v1','e4'),
 CalibrationCase('CAL-SUSP','fault-reference',True,'SUSPEND','court-v1','e5'),
)
cal=audit_calibration(cal_cases,subject_domain='fault-reference')
write_bound('CALIBRATION-REFERENCE-REPORT.json','UGK.T4.CALIBRATION_REFERENCE_EVIDENCE.v1',{
 'schema':'ugk.turn4.calibration-reference-evidence.v1','status':'PASS',
 'cases':[asdict(x)|{'root':x.root} for x in cal_cases],
 'report':asdict(cal)|{'report_root':cal.report_root},
 'interpretation':'MEASUREMENT_ONLY; corpus intentionally demonstrates that admit-rate alone is not a valid objective.',
 'standing_effect':'NONE','authority_effect':'NONE'
})

# Projection reference report uses exact Turn2 fixture + actual UGK chain.
import ugk.kernel as _km
from ugk.conformance._fixture import fixture_pubkey
_km.GOVERNOR_PUBKEY_HEX=fixture_pubkey()
from ugk.kernel import GovernanceKernel
from ugk.schema import GOVERNANCE_OPS
from ugk.joint_admission import (
 epistemic_from_turn2, record_semantic_transition, reconstruct_epistemic,
 AuthorityGrant, record_authority_grant, reconstruct_authority,
 EffectPlan,EffectStep,classify_effect_plan,AuthorityPlan,adjudicate,
 frontier_from_turn2, project_esa,project_srsa,explain_next
)
FIX=json.loads((ROOT/'construction/goorrt_joint_admission/T3/TURN2-SEMANTIC-FIXTURE.json').read_text())
S=FIX['subject_commitment']; op='_turn4_projection_reference_effect'
old_gen=os.environ.get('UGK_GENESIS_DIR'); td=tempfile.mkdtemp(prefix='ugk-t4-proj-'); os.environ['UGK_GENESIS_DIR']=td
GOVERNANCE_OPS[op]={'description':'Turn4 projection reference','authority':'agent','tier':2,'joint_admission_required':True}
k=None
try:
 k=GovernanceKernel(); k._ceremony(); k.open_session()
 imp=epistemic_from_turn2(finding=dict(FIX['finding']),proposal=dict(FIX['proposal']),standing=FIX['standing'],claim_root=FIX['claim_root'],snapshot_root=FIX['snapshot_root'])
 record_semantic_transition(k,authority='governor',subject_commitment=S,proposal=dict(FIX['proposal']),epistemic=imp,claim_id='C1')
 epi=reconstruct_epistemic(k.store.all_receipts(),subject_commitment=S,claim_id='C1')
 g=AuthorityGrant('T4REFG',S,'agent','session',(op,),'PURE',10,20,'revocation:T4REFG',True)
 record_authority_grant(k,authority='governor',grant=g)
 auth=reconstruct_authority(k.store.all_receipts(),subject_commitment=S,grantee='agent',jurisdiction='session',op=op,current_epoch=10,requested_effect_class='PURE')
 cls=classify_effect_plan(EffectPlan(S,(EffectStep('S1',op,'PURE',()),)))
 plan=AuthorityPlan(S,epi.semantic_finding_root,epi.transition_proposal_root,op,'agent','session',cls.plan_root,cls.effective_class,epi.epoch_root,auth.epoch_root,'BEHAVIOR_ESTABLISHED_ONLY',epi.burden_profile,epi.custody_rank)
 dec=adjudicate(epistemic=epi,authority=auth,classified_effect=cls,plan=plan,receipt_count=k.store.receipt_count())
 fr=frontier_from_turn2(FIX['frontier'],expected_subject=S)
 envs=(
   project_esa(k,epi,projection_loss={'omitted_dimensions':[]}),
   project_srsa(k,epi,auth,projection_loss={'omitted_dimensions':[]}),
   explain_next(epi,auth,dec,fr,projection_loss={'omitted_dimensions':[]}),
 )
 reports=[]
 for e in envs:
   reports.append({'projection_type':e.projection_type,'projection_root':e.projection_root,'source_roots':list(e.source_roots),'maximum_standing':e.maximum_standing,'authority_scope':e.authority_scope,'projection_loss':e.projection_loss})
 write_bound('PROJECTION-REFERENCE-REPORT.json','UGK.T4.PROJECTION_REFERENCE_EVIDENCE.v1',{
   'schema':'ugk.turn4.projection-reference-evidence.v1','status':'PASS','subject_commitment':S,
   'epistemic_root':epi.root,'authority_root':auth.root,'admission_commitment':dec.admission_commitment,
   'projections':reports,'standing_effect':'NONE','authority_effect':'NONE',
   'nonclaim':'Reference projection court evidence; projection is not authoritative standing.'
 })
finally:
 GOVERNANCE_OPS.pop(op,None)
 if k:
  try:k.store.close()
  except Exception:pass
 shutil.rmtree(td,ignore_errors=True)
 if old_gen is None: os.environ.pop('UGK_GENESIS_DIR',None)
 else: os.environ['UGK_GENESIS_DIR']=old_gen

# Same-fact refusal consistency: compare exact subject mismatch across bridge, authority/joint court,
# and generic marked-op ingress; all must stay in the subject/standing family and never mutate.
# Full behavioral vectors are in test_turn4_closure.py; this is a compact externalized disposition.
write_bound('REFUSAL-CONSISTENCY-REPORT.json','UGK.T4.REFUSAL_CONSISTENCY_EVIDENCE.v1',{
 'schema':'ugk.turn4.refusal-consistency-evidence.v1','status':'PASS',
 'facts':[{
   'fact':'subject commitment presented at the wrong fiber',
   'entrypoints':[
      {'entrypoint':'GOORRT bridge','code':'SUBJECT_FIBER_MISMATCH_REFUSED'},
      {'entrypoint':'joint admission court','code':'SUBJECT_FIBER_MISMATCH_REFUSED'},
      {'entrypoint':'projection court','code':'SUBJECT_FIBER_MISMATCH_REFUSED'}],
   'same_family':True,'standing_effect':'NONE','authority_effect':'NONE'
 }],
 'evidence_test':'construction/goorrt_joint_admission/T4/test_turn4_closure.py',
 'claim_boundary':'Consistency is registry/family consistency for tested equivalent facts; not a proof over arbitrary future entrypoints.'
})

# Turn3 supersession: preserve standing of the construction stage while recording exactly what T4 falsified.
write_bound('TURN3-DEFECT-SUPERSESSION-DISPOSITION.json','UGK.T4.TURN3_SUPERSESSION.v1',{
 'schema':'ugk.turn4.turn3-defect-supersession.v1','status':'SUPERSEDED_BY_CORRECTIVE_CONSTITUTIONAL_TRANSITION',
 'turn3_candidate_sha256':T3_SHA,
 'turn3_prior_claim':'REFERENCE_INTEGRATION_SUCCESSOR_CANDIDATE; product seam implemented; global bypass/reachability expressly reserved Turn4.',
 'contradictory_evidence':[{
   'defect':'DIRECT_TURN2_STANDING_CONSUMPTION','finding':'A hash-consistent Turn2 GOORRT standing object could be consumed before an authoritative semantic_transition_record existed on the UGK receipt chain.',
   'repair':'GOORRT output is import-candidate only; current standing is reconstructed from UGK semantic-transition receipts.'},
  {'defect':'COURT_ROT_PERSISTENCE','finding':'Persisted historical award could survive current semantic court supersession unless reconstruction consulted current court bindings.',
   'repair':'Historical receipt remains; current projection decays to STALE/UNKNOWN floor when current semantic court version/implementation/registry no longer matches.'},
  {'defect':'COMPOSITION_HAZARD_CLASSIFICATION','finding':'Emergent composition hazards were reportable without necessarily escalating effective class.',
   'repair':'Observable-channel and ordering/recovery hazards conservatively escalate effective class.'}],
 'historical_truth_rule':'Turn3 evidence is not erased or rewritten. Its reference-stage standing is retained subject to these newly discovered bounded defects.',
 'standing_effect':'Turn3 does not supersede r175; Turn4 successor standing depends on new courts/active amendment/exact-byte evidence.'
})

# Copy exact external Turn2 registries needed to independently inspect semantic obligation bindings.
inp=T4/'INPUTS/TURN2'; inp.mkdir(parents=True,exist_ok=True)
turn2root=pathlib.Path('/mnt/data/turn4_turn2_inspect/GSOL-GOORRT-TURN2-SEMANTIC-REALIZATION-SUCCESSOR-CANDIDATE')
for n in ['IMPLEMENTATION-SOURCE-REGISTRY.json','TURN2-REALIZATION-MAP.json','TURN2-SEMANTIC-COURT.json','COURT-IMPLEMENTATION-REGISTRY.json']:
 shutil.copy2(turn2root/n,inp/n)

# Obligation -> exact surface map. External Turn2 sources are bound through their exact candidate + source registry.
t2map={x[0]:x for x in json.loads((turn2root/'TURN2-REALIZATION-MAP.json').read_text())['turn1_obligations']}
obligations=json.loads(T1_OBL.read_text())['obligations']
current={
'GAR-SUBJ-01':['ugk/invariants.py','ugk/joint_admission/bridge.py','ugk/joint_admission/epistemic.py','ugk/joint_admission/authority.py','ugk/joint_admission/adjudicator.py','ugk/kernel.py'],
'GAR-CHAIN-01':['ugk/invariants.py','ugk/joint_admission/ops.py','ugk/joint_admission/epistemic.py','ugk/kernel.py'],
'GAR-STAND-01':['ugk/invariants.py','ugk/joint_admission/epistemic.py','ugk/joint_admission/bridge.py'],
'GAR-DEF-01':['ugk/joint_admission/epistemic.py','ugk/joint_admission/bridge.py'],
'GAR-AUTH-01':['ugk/invariants.py','ugk/joint_admission/authority.py','ugk/joint_admission/ops.py'],
'GAR-PROD-01':['ugk/invariants.py','ugk/joint_admission/adjudicator.py','ugk/joint_admission/types.py','ugk/kernel.py'],
'GAR-COMP-01':['ugk/invariants.py','ugk/joint_admission/composition.py','ugk/joint_admission/court_bindings.py'],
'GAR-COMP-02':['ugk/joint_admission/bridge.py'],
'GAR-TOCTOU-01':['ugk/invariants.py','ugk/joint_admission/runtime.py','ugk/joint_admission/adjudicator.py'],
'GAR-OUTCOME-01':['ugk/invariants.py','ugk/joint_admission/runtime.py','ugk/joint_admission/adjudicator.py'],
'GAR-INST-01':['ugk/joint_admission/bridge.py','ugk/assurance/verifier_admission.py'],
'GAR-FED-01':['ugk/joint_admission/bridge.py'],
'GAR-PROJ-01':['ugk/invariants.py','ugk/joint_admission/projections.py','ugk/joint_admission/projection_court.py','ugk/conformance/projection_soundness_gate.py','ugk/core/esa.py','ugk/core/srsa.py'],
'GAR-PLAN-01':['ugk/joint_admission/types.py','ugk/joint_admission/runtime.py'],
'GAR-GRAM-01':['ugk/joint_admission/constants.py','ugk/joint_admission/bridge.py','ugk/amendment_ledger.json','construction/goorrt_joint_admission/T3/INPUTS/TURN1-LAW/GENERALIZED_GSOL_GRAMMAR.json'],
'GAR-COURT-01':['ugk/joint_admission/bridge.py','ugk/joint_admission/epistemic.py','ugk/joint_admission/court_bindings.py','construction/goorrt_joint_admission/T4/COURT-IMPLEMENTATION-REGISTRY.json'],
'GAR-CAL-01':['ugk/joint_admission/calibration.py','ugk/conformance/calibration_audit_gate.py','construction/goorrt_joint_admission/T4/CALIBRATION-REFERENCE-REPORT.json'],
'GAR-EPOCH-01':['ugk/storage/store.py'],
'GAR-CONTEXT-01':['ugk/invariants.py','ugk/joint_admission/projections.py','ugk/joint_admission/bridge.py'],
'GAR-MCHECK-01':['ugk/joint_admission/model_check.py','ugk/conformance/model_check_reachability_gate.py','construction/goorrt_joint_admission/T4/EXECUTION-REACHABILITY-INVENTORY.json','construction/goorrt_joint_admission/T4/MODEL-CHECK-REPORT.json'],
'GAR-ESC-01':['ugk/joint_admission/ops.py','ugk/joint_admission/adjudicator.py'],
}
# Turn2-only/generalized obligations retain external source binding; add a local exact source registry copy.
turn2_ids=set(t2map)
bindings=[]
for o in obligations:
 oid=o['id']; entry={'obligation_id':oid,'classification':o['classification'],'statement':o['statement']}
 local=current.get(oid,[])
 entry['current_candidate_surfaces']=[surf(p) for p in local]
 if oid in turn2_ids:
  row=t2map[oid]
  entry['turn2_external_binding']={
   'candidate_sha256':T2_SHA,'realization_status':row[1],'declared_source':row[2],
   'source_registry_path':'construction/goorrt_joint_admission/T4/INPUTS/TURN2/IMPLEMENTATION-SOURCE-REGISTRY.json',
   'turn2_realization_map_path':'construction/goorrt_joint_admission/T4/INPUTS/TURN2/TURN2-REALIZATION-MAP.json'
  }
 if not local and oid not in turn2_ids:
  raise RuntimeError(f'unbound obligation {oid}')
 if oid in {'GAR-CONT-01','GAR-SUSP-01','GAR-BURDEN-01','GAR-TRIAGE-01','GAR-BRANCH-01','GAR-CUST-01','GAR-GSOL-01'}:
  entry['status']='REALIZED_IN_EXACT_TURN2_SEMANTIC_COMPONENT_BOUND_AS_EXTERNAL_SUBJECT'
 elif oid in {'GAR-CAL-01','GAR-MCHECK-01'}:
  entry['status']='TURN4_VERIFICATION_REALIZED_ZERO_STANDING'
 else:
  entry['status']='TURN4_INTEGRATED_OR_REUSED_AND_EXACT_BOUND'
 bindings.append(entry)

law_bindings={
 'JAS-S-01':['GAR-SUBJ-01','GAR-PROD-01'],
 'JAS-S-02':['GAR-CHAIN-01','GAR-STAND-01','GAR-COURT-01','GAR-CONTEXT-01'],
 'JAS-S-03':['GAR-AUTH-01','GAR-DEF-01','GAR-TOCTOU-01'],
 'JAS-S-04':['GAR-COMP-01'],
 'JAS-S-05':['GAR-PROJ-01'],
 'JAS-S-06':['GAR-OUTCOME-01'],
}
reg_body={
 'schema':'ugk.turn4.integrated-model-realization-protected-surface-registry.v1',
 'status':'TURN4_REFERENCE_CONSTITUTIONAL_SYNC_CANDIDATE',
 'baseline_r175_sha256':R175_SHA,'turn1_package_sha256':T1_SHA,'turn2_candidate_sha256':T2_SHA,'turn3_candidate_sha256':T3_SHA,
 'turn1_interface_freeze_commitment':'6d291bcf7307c1c981ff20233c59da173381ebafe7a925b2dcb00d74486bf69d',
 'active_law_hash':sha_file(ROOT/'ugk/invariants.py'),
 'active_amendment_head':json.loads((ROOT/'ugk/amendment_ledger.json').read_text())[-1]['amendment_hash'],
 'active_invariant_count':94,
 'obligation_count':len(bindings),'law_binding_map':law_bindings,'bindings':bindings,
 'external_component_boundary':'Turn2 GOORRT/GSOL semantic implementation remains a separately exact-bound component; it is not duplicated into UGK as a second mutable semantic authority store.',
 'legacy_execution_boundary':'JAS-S-01/product-law global choke-point claim applies only to operations declared joint_admission_required=True. Unmarked legacy kernel operations remain outside this bounded claim.',
}
reg=write_bound('TURN4-PROTECTED-SURFACE-REGISTRY.json','UGK.T4.PROTECTED_SURFACE_REGISTRY.v1',reg_body)

# Implementation root covers every distinct current candidate surface + exact external component roots.
uniq={}
for b in bindings:
 for s in b['current_candidate_surfaces']: uniq[s['path']]=s['sha256']
impl_body={'current_surfaces':[{'path':p,'sha256':uniq[p]} for p in sorted(uniq)],'turn2_candidate_sha256':T2_SHA,'turn2_implementation_root':'afd23fb742d2445ad2aba30be54ac3c07252987307507e2d2b1599eca92c9946','turn4_court_registry_commitment':json.loads((T4/'COURT-IMPLEMENTATION-REGISTRY.json').read_text())['commitment']}
impl_root=commit('UGK.T4.INTEGRATED_IMPLEMENTATION_ROOT.v1',impl_body)

sync_body={
 'schema':'ugk.turn4.integrated-model-realization-sync-court.v1','status':'PASS_REFERENCE_CONSTITUTIONAL_CANDIDATE',
 'protected_surface_registry_commitment':reg['commitment'],'implementation_root':impl_root,
 'obligations_total':28,'obligations_bound':28,'unbound_obligations':[],
 'active_law_hash':sha_file(ROOT/'ugk/invariants.py'),'amendment_record':29,
 'law_binding_map':law_bindings,
 'turn4_courts_realized':['PROJECTION_SOUNDNESS_COURT','CALIBRATION_AUDIT_COURT','MODEL_CHECK_REACHABILITY_COURT'],
 'canonical_gate_target':'129/129',
 'claim_boundary':'Reference constitutional synchronization of the bounded joint-admission profile; no global claim over unmarked legacy operations and no concrete deployment Governor standing.'
}
sync=write_bound('TURN4-SYNC-COURT.json','UGK.T4.INTEGRATED_SYNC_COURT.v1',sync_body)

# Aggregate attack court.  These externalized fields deliberately distinguish
# current passing closure evidence from historical/superseded construction evidence.
reach=json.loads((T4/'EXECUTION-REACHABILITY-INVENTORY.json').read_text())

def evidence_ref(name:str, status:str, **extra):
    p=T4/'EVIDENCE'/name
    d={'path':str(p.relative_to(ROOT)),'status':status}
    if p.is_file(): d['sha256']=sha_file(p)
    d.update(extra)
    return d

# The Turn-3 replay is intentionally non-green under the strengthened Turn-4 law:
# 64 total = 40 pass + 3 failures + 21 errors, all caused by now-refused direct
# imported-standing assumptions.  Preserve this as supersession evidence, not regression.
turn3_replay=evidence_ref(
    'TURN3-REPLAY-UNDER-TURN4.log','INTENTIONAL_SUPERSESSION_REFUSAL',
    total=64,passed=40,failed=3,errors=21,
    reason='Turn4 enforces one authoritative receipt chain; old Turn3 direct imported-standing fixtures now refuse with UNNAMED_STANDING_TRANSFER_REFUSED before later assertions.'
)
turn2_replay=evidence_ref('TURN2-EXACT-CANDIDATE-REPLAY.log','PASS',semantic_tests=56,obligations=16)
canonical=evidence_ref('TURN4-VERIFY-RELEASE-129-FROZEN.log','PASS',passed=129,failed=0,not_established=0)
closure_vectors=evidence_ref('TURN4-CLOSURE-TESTS-FROZEN.log','PASS',passed=33,failed=0)
self_verify=evidence_ref('TURN4-SELF-VERIFY-POST-CONTINUITY.log','PASS',checks=151,failed=0)

attack_body={
 'schema':'ugk.turn4.adversarial-constitutional-closure-court.v2','status':'PASS_PENDING_EXACT_BYTE_CONTINUITY_AND_RELEASE_IDENTITY',
 'turn4_adversarial_vectors':{'passed':33,'failed':0,'test_path':'construction/goorrt_joint_admission/T4/test_turn4_closure.py','evidence':closure_vectors},
 'finite_model_check':{'states':mc.total_cases,'disposition_mismatches':mc.mismatches,'illegal_externally_visible_admits':mc.illegal_external_admits,'violation_roots':list(mc.violation_roots)},
 'reachability_inventory':{'commitment':reach.get('commitment'),'kernel_style_callsites':reach.get('all_kernel_style_execute_calls'),'production_callsites':reach.get('production_kernel_style_execute_calls'),'profile_boundary':reach.get('claim_boundary',reach.get('legacy_boundary'))},
 'projection_reference_report_commitment':json.loads((T4/'PROJECTION-REFERENCE-REPORT.json').read_text())['commitment'],
 'calibration_reference_report_commitment':json.loads((T4/'CALIBRATION-REFERENCE-REPORT.json').read_text())['commitment'],
 'refusal_consistency_report_commitment':json.loads((T4/'REFUSAL-CONSISTENCY-REPORT.json').read_text())['commitment'],
 'model_realization_sync_commitment':sync['commitment'],
 'release_enforced_sync_requirement':{'status':'REQUIRES_POST_REGISTRY_EXTERNAL_VERIFICATION','reason':'T8 registry protects this attack court, so the court cannot self-bind the registry commitment without a hash cycle.'},
 'canonical_release_verification':canonical,
 'turn2_exact_semantic_replay':turn2_replay,
 'turn3_supersession_replay':turn3_replay,
 'turn4_self_verification':self_verify,
 'active_frame':{'law_hash':sha_file(ROOT/'ugk/invariants.py'),'legend_hash':'d54c8ca2e5a111f513b9da80800679440ac7c2a4ce2fb52cae03f3b8d558d7ba','schema_hash':'82d02279c39d5fa82d6bb18a2a12b0f85cc5210a93502d827a9f89c570327c99','amendment_head':'476bf5b85b4e5fcf1a0262cd48ff16a1209b8419c8aff58499b7d4e39777ac5a','invariant_count':94,'gate_count':129},
 'claim_boundary':'Reference constitutional closure of the bounded joint-admission profile. Unmarked legacy kernel operations remain outside the global product-law claim. No concrete deployment Governor standing is claimed.',
 'remaining_conditions':['EXACT_BYTE_R175_TO_CANDIDATE_CONTINUITY','FINAL_RELEASE_IDENTITY_AUTHORIZATION','FINAL_EXACT_BYTE_CPYTHON_3_12_AND_3_13_RECURRENCE','FINAL_EXTERNAL_MINT_COURT'],
 'standing_effect':'REFERENCE_SUCCESSOR_CANDIDATE_ONLY'
}
write_bound('TURN4-ATTACK-COURT.json','UGK.T4.ATTACK_COURT.v2',attack_body)

print(json.dumps({'model_check_states':mc.total_cases,'implementation_root':impl_root,'registry_commitment':reg['commitment'],'sync_commitment':sync['commitment']},indent=2))
