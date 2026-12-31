from __future__ import annotations
import json, hashlib, unittest, os, tempfile, shutil
from dataclasses import replace
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
TEST_GENESIS=Path(tempfile.mkdtemp(prefix='ugk-turn3-genesis-'))
os.environ['UGK_GENESIS_DIR']=str(TEST_GENESIS)
FIX=json.loads((Path(__file__).parent/'TURN2-SEMANTIC-FIXTURE.json').read_text())
SUBJECT=FIX['subject_commitment']

from ugk.kernel import GovernanceKernel, ProtocolError, GateRefusal, EffectAtomicity
import ugk.kernel as _km
from ugk.conformance._fixture import fixture_pubkey
_km.GOVERNOR_PUBKEY_HEX = fixture_pubkey()  # explicit conformance-only founded posture
from ugk.joint_admission import *
from ugk.joint_admission.composition import CompositionRefusal
from ugk.joint_admission.projections import ProjectionRefusal
from ugk.joint_admission.constants import *

from ugk.joint_admission.court_bindings import *
COMP_IMPL=EFFECT_COMPOSITION_COURT_IMPLEMENTATION_COMMITMENT

OPEN_KERNELS=[]
def kernel():
    k=GovernanceKernel(); k._ceremony(); k.open_session(); OPEN_KERNELS.append(k); return k

def finding(): return dict(FIX['finding'])
def proposal(): return dict(FIX['proposal'])

def epi(state='ESTABLISHED', observable=True):
    base=epistemic_from_turn2(finding=finding(),proposal=proposal(),standing=FIX['standing'],claim_root=FIX['claim_root'],snapshot_root=FIX['snapshot_root'])
    if state==base.state and observable==base.defeaters_observable: return base
    # Conformance-only synthetic state for product-law vectors. The private seal
    # makes post-bridge mutation explicit; production callers do not receive it.
    from ugk.joint_admission.verification import _seal_epistemic
    return _seal_epistemic(replace(base,state=state,defeaters_observable=observable,_verification_seal=None))

def grant(effect='EXTERNAL_IRREVERSIBLE', observable=True, expires=20, op='crp_evidence', grantee='agent'):
    return AuthorityGrant('G1',SUBJECT,grantee,'session',(op,),effect,10,expires,'revocation:G1',observable)

def effectplan(cls='EXTERNAL_IRREVERSIBLE', op='crp_evidence'):
    return EffectPlan(SUBJECT,(EffectStep('S1',op,cls,()),))

def make_plan(ep, ap, classified, op='crp_evidence', authority='agent'):
    return AuthorityPlan(SUBJECT,ep.semantic_finding_root,ep.transition_proposal_root,op,authority,'session',classified.plan_root,classified.effective_class,ep.epoch_root,ap.epoch_root,'BEHAVIOR_ESTABLISHED_ONLY',ep.burden_profile,ep.custody_rank)

class Turn3JointTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEST_GENESIS,ignore_errors=True)
    def tearDown(self):
        while OPEN_KERNELS:
            k=OPEN_KERNELS.pop()
            try: k.store.close()
            except Exception: pass
    def test_001_frozen_turn2_hashes(self):
        self.assertEqual(GRAMMAR_COMMITMENT,'4c44b08446b2b557e6ade59150b72e922223af4bb5deed8046be83ba9cef4120')
        self.assertEqual(TURN2_HANDOFF_COMMITMENT,'536d19a8f08ef687da8e7cd0910fceffc31e39f371b1731e68365d31a8bb9b9d')
    def test_002_semantic_flags_zero_authority(self):
        f=finding(); self.assertFalse(f['may_admit']); self.assertFalse(f['may_activate']); self.assertEqual(f['authority_effect'],'NONE')
    def test_003_bridge_accepts_exact_fixture(self):
        a,b=verify_semantic_inputs(finding(),proposal(),expected_subject=SUBJECT); self.assertEqual(a,finding()['finding_root']); self.assertEqual(b,proposal()['proposal_root'])
    def test_004_subject_leak_refused(self):
        f=finding(); f['subject_commitment']='0'*64
        with self.assertRaises(BridgeRefusal) as c: verify_semantic_inputs(f,proposal(),expected_subject=SUBJECT)
        self.assertEqual(c.exception.code,'SUBJECT_FIBER_MISMATCH_REFUSED')
    def test_005_grammar_drift_refused(self):
        f=finding(); f['grammar_commitment']='0'*64
        with self.assertRaises(BridgeRefusal) as c: verify_semantic_inputs(f,proposal(),expected_subject=SUBJECT)
        self.assertEqual(c.exception.code,'GRAMMAR_DRIFT_REFUSED')
    def test_006_finding_admit_laundering_refused(self):
        f=finding(); f['may_admit']=True
        with self.assertRaises(BridgeRefusal) as c: verify_semantic_inputs(f,proposal(),expected_subject=SUBJECT)
        self.assertEqual(c.exception.code,'UNNAMED_STANDING_TRANSFER_REFUSED')
    def test_007_direct_protected_op_refused(self):
        k=kernel(); n=k.store.receipt_count()
        with self.assertRaises(ProtocolError): k.execute(op='authority_petition_record',authority='agent',parameters={'joint_record':{}})
        self.assertEqual(k.store.receipt_count(),n)
    def test_008_protected_seal_binds_parameters(self):
        from ugk.joint_admission.seal import _mint_governed_execution_seal
        k=kernel(); p={'joint_record':{'x':1}}; seal=_mint_governed_execution_seal('authority_petition_record',p)
        with self.assertRaises(ProtocolError): k.execute(op='authority_petition_record',authority='agent',parameters={'joint_record':{'x':2}},governed_execution_seal=seal)
    def test_009_authority_grant_is_existing_chain_event(self):
        k=kernel(); record_authority_grant(k,authority='governor',grant=grant()); self.assertTrue(k.store.receipts_by_op('authority_grant_record'))
    def test_010_authority_reconstructs_fresh(self):
        k=kernel(); record_authority_grant(k,authority='governor',grant=grant())
        a=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class='EXTERNAL_IRREVERSIBLE')
        self.assertTrue(a.authorized); self.assertTrue(a.revocation_observable)
    def test_011_expired_authority_refused(self):
        k=kernel(); record_authority_grant(k,authority='governor',grant=grant(expires=9))
        a=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class='PURE')
        self.assertFalse(a.authorized); self.assertEqual(a.refusal_code,'AUTHORITY_STALE_REFUSED')
    def test_012_authority_dark_refused(self):
        k=kernel(); record_authority_grant(k,authority='governor',grant=grant(observable=False))
        a=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class='EXTERNAL_IRREVERSIBLE')
        self.assertFalse(a.authorized); self.assertEqual(a.refusal_code,'AUTHORITY_REVOCATION_DARK_REFUSED')
    def test_013_active_authority_defeater_refused(self):
        k=kernel(); g=grant(); record_authority_grant(k,authority='governor',grant=g); record_authority_defeater(k,authority='governor',defeater=AuthorityDefeater(g.grant_id,g.revocation_predicate_commitment,True,True,11))
        a=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=11,requested_effect_class='PURE')
        self.assertFalse(a.authorized); self.assertEqual(a.refusal_code,'AUTHORITY_STALE_REFUSED')
    def test_014_wrong_subject_authority_does_not_leak(self):
        k=kernel(); g=replace(grant(),subject_commitment='1'*64); record_authority_grant(k,authority='governor',grant=g)
        a=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class='PURE'); self.assertFalse(a.authorized)
    def test_015_wrong_grantee_does_not_leak(self):
        k=kernel(); record_authority_grant(k,authority='governor',grant=grant(grantee='other'))
        a=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class='PURE'); self.assertFalse(a.authorized)
    def test_016_single_effect_class(self):
        c=classify_effect_plan(effectplan('STORE_LOCAL'),); self.assertEqual(c.effective_class,'STORE_LOCAL'); self.assertFalse(c.composition_reviewed)
    def test_017_composite_runs_internal_court(self):
        p=EffectPlan(SUBJECT,(EffectStep('a','write','STORE_LOCAL'),EffectStep('b','write2','STORE_LOCAL')))
        c=classify_effect_plan(p); self.assertTrue(c.composition_reviewed); self.assertEqual(c.effective_class,'STORE_LOCAL')
    def test_018_composite_conservative_join(self):
        p=EffectPlan(SUBJECT,(EffectStep('a','a','PURE'),EffectStep('b','b','EXTERNAL_REVERSIBLE')))
        c=classify_effect_plan(p); self.assertEqual(c.conservative_join,'EXTERNAL_REVERSIBLE'); self.assertEqual(c.effective_class,'EXTERNAL_REVERSIBLE')
    def test_019_caller_supplied_composition_court_has_zero_standing(self):
        court=CompositionCourtResult('EFFECT_COMPOSITION_COURT',EFFECT_COMPOSITION_COURT_VERSION,COMP_IMPL,'PURE',True)
        p=EffectPlan(SUBJECT,(EffectStep('a','a','PURE'),EffectStep('b','b','PURE')),court)
        with self.assertRaises(CompositionRefusal) as x: classify_effect_plan(p)
        self.assertEqual(x.exception.code,'EFFECT_COMPOSITION_UNADJUDICATED_REFUSED')
    def test_020_emergent_hazards_are_reported(self):
        p=EffectPlan(SUBJECT,(EffectStep('a','delete-item','STORE_LOCAL',('fs',)),EffectStep('b','overwrite-item','STORE_LOCAL',('fs',))))
        c=classify_effect_plan(p); self.assertIn('ORDERING_RECOVERY_HAZARD',c.hazards); self.assertIn('SHARED_OBSERVABLE_CHANNEL',c.hazards)
    def _authorized(self, cls='EXTERNAL_IRREVERSIBLE'):
        k=kernel(); record_authority_grant(k,authority='governor',grant=grant(effect=cls)); a=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class=cls); return k,a
    def test_021_established_plus_authority_admits_irreversible(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); self.assertEqual(d.disposition,'ADMIT')
    def test_022_speculative_irreversible_reckless_refused(self):
        k,a=self._authorized(); e=epi('SPECULATIVE'); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); self.assertEqual((d.quadrant,d.disposition),('RECKLESS','REFUSE'))
    def test_023_standing_without_authority_escalates(self):
        k=kernel(); e=epi(); c=classify_effect_plan(effectplan('PURE'),); a=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class='PURE'); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); self.assertEqual((d.quadrant,d.disposition,d.continuation),('FRUSTRATED','ESCALATE','PETITION_OR_ESCALATE_AUTHORITY'))
    def test_024_dark_defeater_blocks_visible_effect(self):
        k,a=self._authorized('EXTERNAL_REVERSIBLE'); e=epi('SUPPORTED',False); c=classify_effect_plan(effectplan('EXTERNAL_REVERSIBLE'),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); self.assertNotEqual(d.disposition,'ADMIT')
    def test_025_non_atomic_never_auto_admitted(self):
        k,a=self._authorized('NON_ATOMIC'); e=epi(); c=classify_effect_plan(effectplan('NON_ATOMIC'),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); self.assertEqual(d.disposition,'REFUSE')
    def test_026_plan_hash_mismatch_refused(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); p=replace(p,finding_root='0'*64)
        with self.assertRaises(JointAdmissionRefusal) as x: adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        self.assertEqual(x.exception.code,'PLAN_HASH_MISMATCH_REFUSED')
    def test_027_plan_epoch_mismatch_refused(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=replace(make_plan(e,a,c),semantic_epoch_root='0'*64)
        with self.assertRaises(JointAdmissionRefusal) as x: adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        self.assertEqual(x.exception.code,'EPISTEMIC_AUTHORITY_TOCTOU_REFUSED')
    def test_028_external_validity_window_is_two_internal_receipts(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); self.assertEqual(d.validity_window_receipts,2)
    def test_029_revalidation_epoch_change_refused(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        with self.assertRaises(JointAdmissionRefusal) as x: revalidate(d,current_epistemic_epoch_root='0'*64,current_authority_epoch_root=a.epoch_root,current_receipt_count=d.admission_sequence_basis)
        self.assertEqual(x.exception.code,'EPISTEMIC_AUTHORITY_TOCTOU_REFUSED')
    def test_030_revalidation_window_change_refused(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        with self.assertRaises(JointAdmissionRefusal): revalidate(d,current_epistemic_epoch_root=e.epoch_root,current_authority_epoch_root=a.epoch_root,current_receipt_count=d.admission_sequence_basis+3)
    def test_031_external_effect_executes_with_exact_linkage(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); fired=[]
        execute_joint_plan(k,plan=p,decision=d,parameters={'x':1},effect=lambda:fired.append(1),epistemic_epoch_provider=lambda:e.epoch_root,authority_epoch_provider=lambda:a.epoch_root,idempotency_key='turn3:test:31')
        self.assertEqual(fired,[1]); recs=effect_linkage_receipts(k,p.plan_hash); self.assertGreaterEqual(len(recs),2); self.assertTrue(all(r.parameters['joint_admission']['finding_root']==p.finding_root for r in recs))
    def test_032_effect_success_has_zero_epistemic_standing_marker(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        execute_joint_plan(k,plan=p,decision=d,parameters={},effect=lambda:None,epistemic_epoch_provider=lambda:e.epoch_root,authority_epoch_provider=lambda:a.epoch_root,idempotency_key='turn3:test:32')
        self.assertTrue(all(r.parameters['joint_admission']['effect_success_epistemic_standing']=='NONE' for r in effect_linkage_receipts(k,p.plan_hash)))
    def test_033_authority_revoked_before_effect_aborts_without_effect(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); g=grant(); fired=[]
        # create a changed authority epoch before entering kernel execution
        record_authority_defeater(k,authority='governor',defeater=AuthorityDefeater(g.grant_id,g.revocation_predicate_commitment,True,True,11))
        a2=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=11,requested_effect_class='EXTERNAL_IRREVERSIBLE')
        with self.assertRaises(JointAdmissionRefusal) as x:
            execute_joint_plan(k,plan=p,decision=d,parameters={},effect=lambda:fired.append(1),epistemic_epoch_provider=lambda:e.epoch_root,authority_epoch_provider=lambda:a2.epoch_root,idempotency_key='turn3:test:33')
        self.assertEqual(x.exception.code,'EPISTEMIC_AUTHORITY_TOCTOU_REFUSED'); self.assertEqual(fired,[]); self.assertTrue(any(getattr(r,'effect_abort_reason',None)=='external_effect_not_performed' for r in k.store.receipts_by_op('crp_evidence')))
    def test_034_semantic_transition_refuses_unverified_position(self):
        k=kernel(); e=replace(epi(),_verification_seal=None,source_verified=True)
        with self.assertRaises(GateRefusal): record_semantic_transition(k,authority='governor',subject_commitment=SUBJECT,proposal=proposal(),epistemic=e,claim_id='C1')
    def test_035_semantic_transition_records_verified_standing_on_existing_chain(self):
        k=kernel(); e=epi(); before=k.store.all_receipts()[-1].h_r
        record_semantic_transition(k,authority='governor',subject_commitment=SUBJECT,proposal=proposal(),epistemic=e,claim_id='C1')
        r=k.store.receipts_by_op('semantic_transition_record')[-1]; jr=r.parameters['joint_record']
        self.assertEqual(jr['admitted_floor'],e.floor); self.assertEqual(jr['admitted_ceiling'],e.ceiling); self.assertEqual(jr['source_finding_root'],finding()['finding_root']); self.assertEqual(jr['ugk_prior_receipt_hash'],before); self.assertEqual(jr['authority_effect'],'NONE')
    def test_036_petition_is_zero_authority(self):
        k=kernel(); record_authority_petition(k,authority='agent',subject_commitment=SUBJECT,finding_root=finding()['finding_root'],plan_hash='a'*64,requested_op='crp_evidence',reason='fresh standing but no grant'); r=k.store.receipts_by_op('authority_petition_record')[-1]; self.assertEqual(r.parameters['joint_record']['authority_effect'],'NONE')
    def test_037_esa_requires_loss_declaration(self):
        with self.assertRaises(ProjectionRefusal): project_esa(kernel(),epi(),projection_loss={})
    def test_038_esa_is_derived_and_bounded(self):
        k=kernel(); x=project_esa(k,epi(),projection_loss={'omitted_dimensions':[]}); self.assertEqual(x.maximum_standing,'ESTABLISHED'); self.assertEqual(x.source_roots[0],epi().root); self.assertEqual(len(x.source_roots),2)
    def test_039_srsa_binds_both_positions(self):
        k,a=self._authorized(); x=project_srsa(k,epi(),a,projection_loss={'omitted_dimensions':['branch_detail']}); self.assertEqual(len(x.source_roots),3)
    def test_040_explain_next_surfaces_frustration_exit(self):
        k=kernel(); e=epi(); c=classify_effect_plan(effectplan('PURE'),); a=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class='PURE'); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); fr=frontier_from_turn2(FIX['frontier'],expected_subject=SUBJECT); x=explain_next(e,a,d,fr,projection_loss={'omitted_dimensions':[]}); self.assertEqual(x.payload['continuation'],'PETITION_OR_ESCALATE_AUTHORITY')
    def test_041_explain_next_nonclaim_outcome_bias(self):
        k,a=self._authorized('PURE'); e=epi(); c=classify_effect_plan(effectplan('PURE'),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); fr=frontier_from_turn2(FIX['frontier'],expected_subject=SUBJECT); x=explain_next(e,a,d,fr,projection_loss={'omitted_dimensions':[]}); self.assertEqual(x.payload['explicit_nonclaim'],'EFFECT_SUCCESS_HAS_ZERO_EPISTEMIC_MINT_STANDING')
    def test_042_authority_epoch_ignores_unrelated_receipts(self):
        k,a=self._authorized('PURE'); k.execute(op='test_checkpoint',authority='system',parameters={'n':1}); a2=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class='PURE'); self.assertEqual(a.epoch_root,a2.epoch_root)
    def test_043_authority_epoch_changes_on_defeater(self):
        k,a=self._authorized('PURE'); g=grant(effect='PURE'); record_authority_defeater(k,authority='governor',defeater=AuthorityDefeater(g.grant_id,g.revocation_predicate_commitment,False,True,11)); a2=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=11,requested_effect_class='PURE'); self.assertNotEqual(a.epoch_root,a2.epoch_root)
    def test_044_authorized_does_not_establish(self):
        k,a=self._authorized('PURE'); self.assertTrue(a.authorized); self.assertEqual(finding()['standing_floor'],'ESTABLISHED') # independent fields, no derivation from authority
    def test_045_effect_plan_subject_mismatch_refused_by_plan_link(self):
        k,a=self._authorized('PURE'); e=epi(); c=classify_effect_plan(EffectPlan('2'*64,(EffectStep('s','crp_evidence','PURE'),)),); p=make_plan(e,a,c)
        with self.assertRaises(JointAdmissionRefusal): adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
    def test_046_effect_receipts_reference_admission_commitment(self):
        k,a=self._authorized(); e=epi(); c=classify_effect_plan(effectplan(),); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        execute_joint_plan(k,plan=p,decision=d,parameters={},effect=lambda:None,epistemic_epoch_provider=lambda:e.epoch_root,authority_epoch_provider=lambda:a.epoch_root,idempotency_key='turn3:test:46'); self.assertTrue(all(r.parameters['joint_admission']['admission_commitment']==d.admission_commitment for r in effect_linkage_receipts(k,p.plan_hash)))
    def test_047_no_parallel_epistemic_store_module(self):
        names={p.name for p in (ROOT/'ugk/joint_admission').glob('*.py')}; self.assertNotIn('ledger.py',names); self.assertNotIn('store.py',names)
    def test_048_protected_semantic_op_is_bs01_declared(self):
        from ugk.schema import GOVERNANCE_OPS; self.assertIn('semantic_transition_record',GOVERNANCE_OPS)
    def test_049_protected_authority_ops_bs01_declared(self):
        from ugk.schema import GOVERNANCE_OPS
        for n in ('authority_grant_record','authority_defeater_record','authority_petition_record'): self.assertIn(n,GOVERNANCE_OPS)
    def test_050_caller_supplied_epistemic_position_has_zero_admission_standing(self):
        k,a=self._authorized('PURE'); good=epi(); e=replace(good,source_verified=False); c=classify_effect_plan(effectplan('PURE'),); p=make_plan(e,a,c)
        with self.assertRaises(JointAdmissionRefusal) as x: adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        self.assertEqual(x.exception.code,'UNNAMED_STANDING_TRANSFER_REFUSED')
    def test_051_turn2_standing_tamper_refused(self):
        s=dict(FIX['standing']); s['ceiling']='UNKNOWN'
        with self.assertRaises(BridgeRefusal): epistemic_from_turn2(finding=finding(),proposal=proposal(),standing=s,claim_root=FIX['claim_root'],snapshot_root=FIX['snapshot_root'])
    def test_052_legacy_kernel_effect_path_not_claimed_as_joint(self):
        k=kernel(); fired=[]; k.execute(op='crp_evidence',authority='system',parameters={},gate=lambda:True,effect=lambda:fired.append(1),effect_atomicity=EffectAtomicity.PURE); self.assertEqual(fired,[1])

    def test_053_post_bridge_epistemic_mutation_loses_verification(self):
        k,a=self._authorized('PURE'); good=epi(); altered=replace(good,state='SPECULATIVE')
        c=classify_effect_plan(effectplan('PURE')); p=make_plan(altered,a,c)
        with self.assertRaises(JointAdmissionRefusal) as x:
            adjudicate(epistemic=altered,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        self.assertEqual(x.exception.code,'UNNAMED_STANDING_TRANSFER_REFUSED')
    def test_054_caller_supplied_authority_wrapper_loses_verification(self):
        k,a=self._authorized('PURE'); forged=replace(a,_verification_seal=None,source_verified=True); e=epi(); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,forged,c)
        with self.assertRaises(JointAdmissionRefusal) as x:
            adjudicate(epistemic=e,authority=forged,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        self.assertEqual(x.exception.code,'UNNAMED_STANDING_TRANSFER_REFUSED')
    def test_055_turn2_frontier_exact_root_verified(self):
        fr=frontier_from_turn2(FIX['frontier'],expected_subject=SUBJECT); self.assertTrue(fr.source_verified); self.assertEqual(fr.source_frontier_root,FIX['frontier']['frontier_root'])
    def test_056_turn2_frontier_tamper_refused(self):
        fr=dict(FIX['frontier']); fr['lawful_next_transition_ids']=['INJECTED']
        with self.assertRaises(BridgeRefusal) as x: frontier_from_turn2(fr,expected_subject=SUBJECT)
        self.assertEqual(x.exception.code,'GRAMMAR_DRIFT_REFUSED')
    def test_057_explain_next_refuses_forged_frontier_wrapper(self):
        k,a=self._authorized('PURE'); e=epi(); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        fr=frontier_from_turn2(FIX['frontier'],expected_subject=SUBJECT); forged=replace(fr,_verification_seal=None,source_verified=True)
        with self.assertRaises(ProjectionRefusal) as x: explain_next(e,a,d,forged,projection_loss={'omitted_dimensions':[]})
        self.assertEqual(x.exception.code,'UNNAMED_STANDING_TRANSFER_REFUSED')
    def test_058_composition_court_binding_is_internal_not_caller_supplied(self):
        court=CompositionCourtResult('EFFECT_COMPOSITION_COURT',EFFECT_COMPOSITION_COURT_VERSION,COMP_IMPL,'PURE',True)
        p=EffectPlan(SUBJECT,(EffectStep('a','a','PURE'),EffectStep('b','b','PURE')),court)
        with self.assertRaises(CompositionRefusal): classify_effect_plan(p)
    def test_059_joint_decision_uses_internal_court_roots(self):
        k,a=self._authorized('PURE'); e=epi(); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count())
        self.assertEqual(d.court_version_roots,realized_court_roots())
    def test_060_srsa_uses_canonical_ten_axis_vector(self):
        k,a=self._authorized('PURE'); x=project_srsa(k,epi(),a,projection_loss={'omitted_dimensions':[]}); self.assertEqual(len(x.payload['reliance_axes']),10); self.assertIn('AdSA',x.payload['reliance_axes']); self.assertIn('ESA',x.payload['reliance_axes'])

    def test_061_authority_epoch_is_subject_fibered(self):
        k,a=self._authorized('PURE'); before=a.epoch_root
        other=replace(grant(effect='PURE'),grant_id='G-other',subject_commitment='9'*64)
        record_authority_grant(k,authority='governor',grant=other)
        a2=reconstruct_authority(k.store.all_receipts(),subject_commitment=SUBJECT,grantee='agent',jurisdiction='session',op='crp_evidence',current_epoch=10,requested_effect_class='PURE')
        self.assertEqual(before,a2.epoch_root)
    def test_062_forged_classified_effect_refused(self):
        k,a=self._authorized('PURE'); e=epi(); good=classify_effect_plan(effectplan('PURE')); forged=replace(good,_verification_seal=None,effective_class='PURE'); p=make_plan(e,a,forged)
        with self.assertRaises(JointAdmissionRefusal) as x: adjudicate(epistemic=e,authority=a,classified_effect=forged,plan=p,receipt_count=k.store.receipt_count())
        self.assertEqual(x.exception.code,'EFFECT_COMPOSITION_UNADJUDICATED_REFUSED')
    def test_063_forged_joint_decision_cannot_execute(self):
        k,a=self._authorized('PURE'); e=epi(); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); forged=replace(d,_verification_seal=None,disposition='ADMIT')
        with self.assertRaises(JointAdmissionRefusal) as x: execute_joint_plan(k,plan=p,decision=forged,parameters={},effect=lambda:None,epistemic_epoch_provider=lambda:e.epoch_root,authority_epoch_provider=lambda:a.epoch_root)
        self.assertEqual(x.exception.code,'UNNAMED_STANDING_TRANSFER_REFUSED')
    def test_064_post_adjudication_decision_mutation_loses_verification(self):
        k,a=self._authorized('PURE'); e=epi(); c=classify_effect_plan(effectplan('PURE')); p=make_plan(e,a,c); d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=k.store.receipt_count()); altered=replace(d,maximum_claim='INFLATED')
        with self.assertRaises(ProjectionRefusal): explain_next(e,a,altered,frontier_from_turn2(FIX['frontier'],expected_subject=SUBJECT),projection_loss={'omitted_dimensions':[]})

if __name__=='__main__': unittest.main(verbosity=2)
