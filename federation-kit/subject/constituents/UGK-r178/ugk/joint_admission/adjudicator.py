from __future__ import annotations
from dataclasses import asdict
from .types import *
from .constants import GRAMMAR_COMMITMENT
from .canonical import commitment
from .verification import verify_epistemic_chain, verify_authority, verify_classified_effect, _seal_decision
from .court_bindings import realized_court_roots

EPI_CEILING={
 'DARK':'PURE','UNKNOWN':'STORE_LOCAL','SPECULATIVE':'EXTERNAL_REVERSIBLE','SUPPORTED':'EXTERNAL_REVERSIBLE','ESTABLISHED':'EXTERNAL_IRREVERSIBLE',
 'STALE':'PURE','CONTESTED':'PURE','SUSPENDED':'PURE'
}

class JointAdmissionRefusal(Exception):
    def __init__(self, code, detail=''): self.code=code; self.detail=detail; super().__init__(f'{code}:{detail}')

def adjudicate(*, epistemic:EpistemicPosition, authority:AuthorityPosition, classified_effect:ClassifiedEffectPlan, plan:AuthorityPlan, receipt_count:int, validity_window_receipts:int|None=None) -> JointAdmissionDecision:
    if not verify_epistemic_chain(epistemic) or not verify_authority(authority):
        raise JointAdmissionRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','unverified-position-source')
    if not verify_classified_effect(classified_effect):
        raise JointAdmissionRefusal('EFFECT_COMPOSITION_UNADJUDICATED_REFUSED','unverified-classification-source')
    finding_root=epistemic.semantic_finding_root; proposal_root=epistemic.transition_proposal_root
    if not finding_root or not proposal_root or not epistemic.burden_profile:
        raise JointAdmissionRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','incomplete-semantic-source')
    if epistemic.subject_commitment!=plan.subject_commitment or authority.subject_commitment!=plan.subject_commitment or classified_effect.subject_commitment!=plan.subject_commitment:
        raise JointAdmissionRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','position-subject')
    if plan.finding_root!=finding_root or plan.transition_proposal_root!=proposal_root:
        raise JointAdmissionRefusal('PLAN_HASH_MISMATCH_REFUSED','plan-semantic-linkage')
    if plan.effect_plan_root!=classified_effect.plan_root or plan.effect_atomicity!=classified_effect.effective_class:
        raise JointAdmissionRefusal('PLAN_HASH_MISMATCH_REFUSED','plan-effect-linkage')
    if plan.semantic_epoch_root!=epistemic.epoch_root or plan.authority_epoch_root!=authority.epoch_root:
        raise JointAdmissionRefusal('EPISTEMIC_AUTHORITY_TOCTOU_REFUSED','plan-epoch-linkage')
    if plan.burden_profile!=epistemic.burden_profile or plan.custody_rank!=epistemic.custody_rank:
        raise JointAdmissionRefusal('PLAN_HASH_MISMATCH_REFUSED','plan-burden-custody-linkage')
    if epistemic.state not in EPI_CEILING: raise JointAdmissionRefusal('COURT_REQUIRED_REFUSED',f'unknown-epistemic:{epistemic.state}')
    epi_ok=EFFECT_RANK[classified_effect.effective_class] <= EFFECT_RANK[EPI_CEILING[epistemic.state]] and epistemic.defeaters_observable
    auth_ok=authority.authorized and authority.fresh and EFFECT_RANK[classified_effect.effective_class] <= EFFECT_RANK[authority.effect_ceiling]
    external = EFFECT_RANK[classified_effect.effective_class] >= EFFECT_RANK['EXTERNAL_REVERSIBLE']
    if external and not authority.revocation_observable: auth_ok=False
    if epi_ok and auth_ok: quadrant='JOINTLY_ELIGIBLE'; disp='ADMIT'; cont=None; refusal=None
    elif (not epi_ok) and auth_ok: quadrant='RECKLESS'; disp='REFUSE'; cont='ACQUIRE_EPISTEMIC_STANDING_OR_REDUCE_EFFECT_CLASS'; refusal='DEFEATER_DARK_REFUSED' if not epistemic.defeaters_observable else 'COURT_REQUIRED_REFUSED'
    elif epi_ok and (not auth_ok): quadrant='FRUSTRATED'; disp='ESCALATE'; cont='PETITION_OR_ESCALATE_AUTHORITY'; refusal=authority.refusal_code or 'AUTHORITY_STALE_REFUSED'
    else: quadrant='UNREADY'; disp='DEFER'; cont='FOLLOW_TYPED_CONTINUATION'; refusal=authority.refusal_code or 'COURT_REQUIRED_REFUSED'
    if validity_window_receipts is None:
        validity_window_receipts = 2 if classified_effect.effective_class in {'EXTERNAL_REVERSIBLE','EXTERNAL_IRREVERSIBLE'} else 0
    return _seal_decision(JointAdmissionDecision(plan.subject_commitment,disp,quadrant,'JOINT_ADMISSION_COURT',EPI_CEILING[epistemic.state],plan.maximum_claim_after_success,cont,refusal,plan.plan_hash,finding_root,proposal_root,epistemic.epoch_root,authority.epoch_root,GRAMMAR_COMMITMENT,realized_court_roots(),receipt_count,validity_window_receipts,classified_effect.effective_class,epistemic.burden_profile,epistemic.custody_rank))

def revalidate(decision:JointAdmissionDecision, *, current_epistemic_epoch_root:str, current_authority_epoch_root:str, current_receipt_count:int) -> None:
    if decision.disposition!='ADMIT': raise JointAdmissionRefusal(decision.refusal_code or 'COURT_REQUIRED_REFUSED','not-admitted')
    if current_epistemic_epoch_root!=decision.epistemic_epoch_root or current_authority_epoch_root!=decision.authority_epoch_root:
        raise JointAdmissionRefusal('EPISTEMIC_AUTHORITY_TOCTOU_REFUSED','epoch-changed')
    if current_receipt_count > decision.admission_sequence_basis + decision.validity_window_receipts:
        raise JointAdmissionRefusal('EPISTEMIC_AUTHORITY_TOCTOU_REFUSED','window-exceeded')
