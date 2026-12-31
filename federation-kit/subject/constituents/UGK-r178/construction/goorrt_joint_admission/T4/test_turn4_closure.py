from __future__ import annotations
import json, os, tempfile, shutil, unittest
from dataclasses import replace
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
TEST_GENESIS=Path(tempfile.mkdtemp(prefix='ugk-turn4-genesis-'))
os.environ['UGK_GENESIS_DIR']=str(TEST_GENESIS)
FIX=json.loads((ROOT/'construction/goorrt_joint_admission/T3/TURN2-SEMANTIC-FIXTURE.json').read_text())
SUBJECT=FIX['subject_commitment']

from ugk.kernel import GovernanceKernel, ProtocolError, EffectAtomicity
import ugk.kernel as _km
from ugk.conformance._fixture import fixture_pubkey
_km.GOVERNOR_PUBKEY_HEX=fixture_pubkey()
from ugk.schema import GOVERNANCE_OPS
from ugk.joint_admission import *
from ugk.joint_admission.verification import verify_epistemic_chain, verify_projection
from ugk.joint_admission.projection_court import audit_projection, ProjectionCourtRefusal, MANDATORY_OMISSIONS
from ugk.joint_admission.calibration import CalibrationCase, audit_calibration, CalibrationRefusal
from ugk.joint_admission.model_check import run_model_check
from ugk.joint_admission.bridge import BridgeRefusal, turn2_commitment
from ugk.joint_admission.composition import CompositionRefusal

OPEN=[]
JOINT_OP='_turn4_joint_effect'

def kernel():
    k=GovernanceKernel(); k._ceremony(); k.open_session(); OPEN.append(k); return k

def finding(): return dict(FIX['finding'])
def proposal(): return dict(FIX['proposal'])

def import_epi():
    return epistemic_from_turn2(finding=finding(),proposal=proposal(),standing=FIX['standing'],claim_root=FIX['claim_root'],snapshot_root=FIX['snapshot_root'])

def chain_epi(k):
    e=import_epi()
    record_semantic_transition(k,authority='governor',subject_commitment=SUBJECT,proposal=proposal(),epistemic=e,claim_id='C1')
    return reconstruct_epistemic(k.store.all_receipts(),subject_commitment=SUBJECT,claim_id='C1')

def grant(op=JOINT_OP,effect='EXTERNAL_IRREVERSIBLE', observable=True, expires=20):
    return AuthorityGrant('T4G1',SUBJECT,'agent','session',(op,),effect,10,expires,'revocation:T4G1',observable)

def authority(k,op=JOINT_OP,effect='EXTERNAL_IRREVERSIBLE', observable=True, expires=20,current=10):
    g=grant(op,effect,observable,expires); record_authority_grant(k,authority='governor',grant=g)
    return reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op=op,current_epoch=current,requested_effect_class=effect)

def effectplan(cls='EXTERNAL_IRREVERSIBLE',op=JOINT_OP,channels=()):
    return EffectPlan(SUBJECT,(EffectStep('S1',op,cls,tuple(channels)),))

def make_plan(e,a,c,op=JOINT_OP):
    return AuthorityPlan(SUBJECT,e.semantic_finding_root,e.transition_proposal_root,op,'agent','session',c.plan_root,c.effective_class,e.epoch_root,a.epoch_root,'BEHAVIOR_ESTABLISHED_ONLY',e.burden_profile,e.custody_rank)

class Turn4ClosureTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls): shutil.rmtree(TEST_GENESIS,ignore_errors=True)
    def setUp(self):
        GOVERNANCE_OPS[JOINT_OP]={'description':'Turn4 joint-profile test effect','authority':'agent','tier':2,'joint_admission_required':True}
    def tearDown(self):
        GOVERNANCE_OPS.pop(JOINT_OP,None)
        while OPEN:
            k=OPEN.pop()
            try:k.store.close()
            except Exception:pass

    def test_001_turn3_import_is_not_chain_standing(self):
        self.assertFalse(verify_epistemic_chain(import_epi()))
    def test_002_direct_import_cannot_joint_admit(self):
        k=kernel(); e=import_epi(); a=authority(k,effect='PURE'); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,a,c)
        with self.assertRaises(JointAdmissionRefusal) as x: adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        self.assertEqual(x.exception.code,'UNNAMED_STANDING_TRANSFER_REFUSED')
    def test_003_governed_transition_reconstructs_chain_standing(self):
        k=kernel(); e=chain_epi(k); self.assertTrue(verify_epistemic_chain(e)); self.assertEqual(e.state,'ESTABLISHED')
    def test_004_epistemic_epoch_changes_on_new_transition_receipt(self):
        k=kernel(); e1=chain_epi(k); imp=import_epi(); record_semantic_transition(k,authority='governor',subject_commitment=SUBJECT,proposal=proposal(),epistemic=imp,claim_id='C1'); e2=reconstruct_epistemic(k.store.all_receipts(),subject_commitment=SUBJECT,claim_id='C1'); self.assertNotEqual(e1.epoch_root,e2.epoch_root)
    def test_005_no_semantic_receipt_refuses_reconstruction(self):
        k=kernel()
        with self.assertRaises(EpistemicReconstructionRefusal): reconstruct_epistemic(k.store.all_receipts(),subject_commitment=SUBJECT,claim_id='C1')

    def test_006_stale_court_version_self_consistent_envelope_refused(self):
        f=finding(); f['court_version']='goorrt-semantic-turn2.old.v0'; body={k:f[k] for k in ('subject_commitment','grammar_commitment','finding_root','proposal_root','correspondence','standing_floor','standing_ceiling','dependencies','custody_position','defeater_set','court_version','maximum_claim','may_admit','may_activate','authority_effect')}; f['envelope_root']=turn2_commitment('GOORRT.T2.SEMANTIC_FINDING_ENVELOPE.v1',body)
        with self.assertRaises(BridgeRefusal) as x: verify_semantic_inputs(f,proposal(),expected_subject=SUBJECT)
        self.assertEqual(x.exception.code,'COURT_VERSION_STALE_REFUSED')
    def test_007_envelope_metadata_tamper_refused(self):
        f=finding(); f['maximum_claim']='INFLATED'
        with self.assertRaises(BridgeRefusal) as x: verify_semantic_inputs(f,proposal(),expected_subject=SUBJECT)
        self.assertEqual(x.exception.code,'GRAMMAR_DRIFT_REFUSED')
    def test_008_current_envelope_still_accepts(self): self.assertEqual(verify_semantic_inputs(finding(),proposal(),expected_subject=SUBJECT)[0],finding()['finding_root'])

    def test_009_pure_shared_channel_escalates_irreversible(self):
        p=EffectPlan(SUBJECT,(EffectStep('a','probe-a','PURE',('net',)),EffectStep('b','probe-b','PURE',('net',))))
        c=classify_effect_plan(p); self.assertIn('SHARED_OBSERVABLE_CHANNEL',c.hazards); self.assertEqual(c.effective_class,'EXTERNAL_IRREVERSIBLE')
    def test_010_delete_overwrite_escalates_non_atomic(self):
        p=EffectPlan(SUBJECT,(EffectStep('a','delete-x','EXTERNAL_REVERSIBLE',('fs',)),EffectStep('b','overwrite-x','EXTERNAL_REVERSIBLE',('fs',))))
        c=classify_effect_plan(p); self.assertEqual(c.effective_class,'NON_ATOMIC'); self.assertIn('ORDERING_RECOVERY_HAZARD',c.hazards)
    def test_011_simple_composite_remains_join(self):
        p=EffectPlan(SUBJECT,(EffectStep('a','a','PURE',('a',)),EffectStep('b','b','STORE_LOCAL',('b',))))
        c=classify_effect_plan(p); self.assertEqual(c.effective_class,'STORE_LOCAL')

    def test_012_marked_joint_op_direct_execute_refused_zero_effect(self):
        k=kernel(); fired=[]; n=k.store.receipt_count()
        with self.assertRaises(ProtocolError): k.execute(op=JOINT_OP,authority='agent',parameters={},gate=lambda:True,effect=lambda:fired.append(1),effect_atomicity=EffectAtomicity.PURE)
        self.assertEqual(fired,[]); self.assertEqual(k.store.receipt_count(),n)
    def test_013_marked_joint_op_executes_via_joint_plan(self):
        k=kernel(); e=chain_epi(k); a=authority(k,effect='PURE'); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); fired=[]
        execute_joint_plan(k,plan=p,decision=d,parameters={},effect=lambda:fired.append(1),epistemic_epoch_provider=lambda:e.epoch_root,authority_epoch_provider=lambda:a.epoch_root)
        self.assertEqual(fired,[1]); self.assertTrue(effect_linkage_receipts(k,p.plan_hash))
    def test_014_marked_joint_op_seal_binds_parameters(self):
        k=kernel(); e=chain_epi(k); a=authority(k,effect='PURE'); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        from ugk.joint_admission.seal import _mint_joint_effect_seal
        linked={'subject_commitment':p.subject_commitment,'finding_root':p.finding_root,'transition_proposal_root':p.transition_proposal_root,'plan_hash':p.plan_hash,'admission_commitment':d.admission_commitment,'epistemic_epoch_root':d.epistemic_epoch_root,'authority_epoch_root':d.authority_epoch_root,'effect_atomicity':d.effect_atomicity,'maximum_claim_after_success':p.maximum_claim_after_success,'effect_success_epistemic_standing':'NONE'}
        params={'joint_admission':linked}; seal=_mint_joint_effect_seal(JOINT_OP,params,d); params2={'joint_admission':dict(linked),'x':1}
        with self.assertRaises(ProtocolError): k.execute(op=JOINT_OP,authority='agent',parameters=params2,gate=lambda:True,effect=lambda:None,effect_atomicity=EffectAtomicity.PURE,joint_effect_seal=seal)
    def test_015_unmarked_legacy_op_explicitly_remains_outside_profile(self):
        k=kernel(); fired=[]; k.execute(op='crp_evidence',authority='system',parameters={},gate=lambda:True,effect=lambda:fired.append(1),effect_atomicity=EffectAtomicity.PURE); self.assertEqual(fired,[1])

    def _proj_fixture(self):
        k=kernel(); e=chain_epi(k); a=authority(k,effect='PURE'); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); fr=frontier_from_turn2(FIX['frontier'],expected_subject=SUBJECT); return k,e,a,d,fr
    def test_016_esa_projection_is_court_sealed(self):
        k,e,a,d,fr=self._proj_fixture(); x=project_esa(k,e,projection_loss={'omitted_dimensions':[]}); self.assertTrue(verify_projection(x)); self.assertTrue(MANDATORY_OMISSIONS['ESA'].issubset(set(x.projection_loss['omitted_dimensions'])))
    def test_017_srsa_projection_no_authority_inflation(self):
        k,e,a,d,fr=self._proj_fixture(); x=project_srsa(k,e,a,projection_loss={'omitted_dimensions':[]}); r=audit_projection(x,epistemic=e,authority=a); self.assertTrue(r.no_inflation); self.assertEqual(x.authority_scope,a.effect_ceiling)
    def test_018_explain_next_propagates_upstream_loss(self):
        k,e,a,d,fr=self._proj_fixture(); x=explain_next(e,a,d,fr,projection_loss={'omitted_dimensions':[]}); self.assertEqual(x.projection_loss['upstream_frontier_loss'],dict(fr.projection_loss)); self.assertTrue(verify_projection(x))
    def test_019_projection_standing_inflation_refused(self):
        k,e,a,d,fr=self._proj_fixture(); x=project_esa(k,e,projection_loss={'omitted_dimensions':[]}); forged=replace(x,maximum_standing='INFLATED',_verification_seal=None)
        with self.assertRaises(ProjectionCourtRefusal) as c: audit_projection(forged,epistemic=e)
        self.assertEqual(c.exception.code,'PROJECTION_STANDING_INFLATION_REFUSED')
    def test_020_projection_loss_omission_refused(self):
        k,e,a,d,fr=self._proj_fixture(); x=project_esa(k,e,projection_loss={'omitted_dimensions':[]}); loss=dict(x.projection_loss); loss['omitted_dimensions']=[]; forged=replace(x,projection_loss=loss,_verification_seal=None)
        with self.assertRaises(ProjectionCourtRefusal) as c: audit_projection(forged,epistemic=e)
        self.assertEqual(c.exception.code,'PROJECTION_LOSS_UNDECLARED_REFUSED')
    def test_021_projection_mutation_loses_seal(self):
        k,e,a,d,fr=self._proj_fixture(); x=project_esa(k,e,projection_loss={'omitted_dimensions':[]}); self.assertFalse(verify_projection(replace(x,payload={'ceiling':'INFLATED'})))

    def test_022_calibration_confusion_matrix(self):
        cs=(CalibrationCase('1','fault',True,'ADMIT','c1','e1'),CalibrationCase('2','fault',False,'REFUSE','c1','e2'),CalibrationCase('3','fault',False,'ADMIT','c1','e3'),CalibrationCase('4','fault',True,'REFUSE','c1','e4'),CalibrationCase('5','fault',True,'SUSPEND','c1','e5'))
        r=audit_calibration(cs,subject_domain='fault'); self.assertEqual((r.true_positive,r.true_negative,r.false_positive,r.false_negative,r.suspend_count),(1,1,1,1,1)); self.assertEqual(r.coverage,'4/5'); self.assertEqual(r.sensitivity,'1/2'); self.assertEqual(r.specificity,'1/2'); self.assertEqual(r.standing_effect,'NONE')
    def test_023_calibration_does_not_mutate_kernel(self):
        k=kernel(); n=k.store.receipt_count(); audit_calibration((CalibrationCase('1','x',True,'ADMIT','c','e'),),subject_domain='x'); self.assertEqual(k.store.receipt_count(),n)
    def test_024_calibration_subject_fiber(self):
        with self.assertRaises(CalibrationRefusal) as x: audit_calibration((CalibrationCase('1','a',True,'ADMIT','c','e'),),subject_domain='b')
        self.assertEqual(x.exception.code,'SUBJECT_FIBER_MISMATCH_REFUSED')
    def test_025_calibration_duplicate_case_refused(self):
        c=CalibrationCase('1','a',True,'ADMIT','c','e')
        with self.assertRaises(CalibrationRefusal): audit_calibration((c,c),subject_domain='a')

    def test_026_model_check_all_product_states(self):
        r=run_model_check(); self.assertEqual(r.total_cases,3200); self.assertEqual(r.mismatches,0); self.assertEqual(r.illegal_external_admits,0); self.assertTrue(r.subject_fiber_attack_refused); self.assertFalse(r.violation_roots)
    def test_027_model_check_legacy_boundary_explicit(self): self.assertIn('UNMARKED_LEGACY_OPS_REMAIN_REACHABLE',run_model_check().legacy_boundary)

    def test_028_toctou_semantic_chain_change_refuses(self):
        k=kernel(); e=chain_epi(k); a=authority(k,effect='EXTERNAL_IRREVERSIBLE'); c=classify_effect_plan(effectplan()); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); imp=import_epi(); record_semantic_transition(k,authority='governor',subject_commitment=SUBJECT,proposal=proposal(),epistemic=imp,claim_id='C1'); e2=reconstruct_epistemic(k.store.all_receipts(),subject_commitment=SUBJECT,claim_id='C1')
        with self.assertRaises(JointAdmissionRefusal) as x: revalidate(d,current_epistemic_epoch_root=e2.epoch_root,current_authority_epoch_root=a.epoch_root,current_receipt_count=k.store.receipt_count())
        self.assertEqual(x.exception.code,'EPISTEMIC_AUTHORITY_TOCTOU_REFUSED')
    def test_029_toctou_authority_defeater_refuses(self):
        k=kernel(); e=chain_epi(k); a=authority(k,effect='EXTERNAL_IRREVERSIBLE'); c=classify_effect_plan(effectplan()); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); g=grant(); record_authority_defeater(k,authority='governor',defeater=AuthorityDefeater(g.grant_id,g.revocation_predicate_commitment,True,True,11)); a2=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op=JOINT_OP,current_epoch=11,requested_effect_class='EXTERNAL_IRREVERSIBLE')
        with self.assertRaises(JointAdmissionRefusal): revalidate(d,current_epistemic_epoch_root=e.epoch_root,current_authority_epoch_root=a2.epoch_root,current_receipt_count=k.store.receipt_count())

    def test_030_same_fact_subject_refusal_code_bridge(self):
        f=finding(); f['subject_commitment']='0'*64
        with self.assertRaises(BridgeRefusal) as x: verify_semantic_inputs(f,proposal(),expected_subject=SUBJECT)
        self.assertEqual(x.exception.code,'SUBJECT_FIBER_MISMATCH_REFUSED')
    def test_031_same_fact_subject_refusal_code_joint(self):
        k=kernel(); e=chain_epi(k); a=authority(k,effect='PURE'); c=classify_effect_plan(EffectPlan('0'*64,(EffectStep('s',JOINT_OP,'PURE'),))); p=make_plan(e,a,c)
        with self.assertRaises(JointAdmissionRefusal) as x: adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        self.assertEqual(x.exception.code,'SUBJECT_FIBER_MISMATCH_REFUSED')
    def test_032_effect_success_has_zero_epistemic_mint_standing(self):
        k=kernel(); e=chain_epi(k); a=authority(k,effect='PURE'); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); execute_joint_plan(k,plan=p,decision=d,parameters={},effect=lambda:'ok',epistemic_epoch_provider=lambda:e.epoch_root,authority_epoch_provider=lambda:a.epoch_root); rs=effect_linkage_receipts(k,p.plan_hash); self.assertTrue(rs); self.assertTrue(all(r.parameters['joint_admission']['effect_success_epistemic_standing']=='NONE' for r in rs))

    def test_033_persisted_award_decays_when_current_court_rotates(self):
        k=kernel(); e1=chain_epi(k); self.assertEqual(e1.state,'ESTABLISHED')
        import ugk.joint_admission.epistemic as em
        old=em.TURN2_SEMANTIC_COURT_VERSION
        try:
            em.TURN2_SEMANTIC_COURT_VERSION=old+'-superseded'
            e2=em.reconstruct_epistemic(k.store.all_receipts(),subject_commitment=SUBJECT,claim_id='C1')
            self.assertEqual(e2.state,'STALE'); self.assertEqual(e2.floor,'UNKNOWN'); self.assertIn('STALE',e2.qualifiers); self.assertNotEqual(e2.maximum_claim,e1.maximum_claim)
        finally:
            em.TURN2_SEMANTIC_COURT_VERSION=old

if __name__=='__main__': unittest.main(verbosity=2)
