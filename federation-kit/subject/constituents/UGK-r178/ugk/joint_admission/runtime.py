from __future__ import annotations
from dataclasses import asdict
from typing import Callable, Any
from ugk.kernel import EffectAtomicity, ExternalEffectNotPerformed
from .adjudicator import JointAdmissionDecision, revalidate, JointAdmissionRefusal
from .canonical import commitment
from .types import AuthorityPlan
from .verification import verify_decision
from .seal import _mint_joint_effect_seal

ATOMICITY_ENUM={
 'PURE':EffectAtomicity.PURE,'STORE_LOCAL':EffectAtomicity.STORE_LOCAL,
 'EXTERNAL_REVERSIBLE':EffectAtomicity.EXTERNAL_REVERSIBLE,
 'EXTERNAL_IRREVERSIBLE':EffectAtomicity.EXTERNAL_IRREVERSIBLE,
 'NON_ATOMIC':EffectAtomicity.NON_ATOMIC,
}

def execute_joint_plan(kernel, *, plan:AuthorityPlan, decision:JointAdmissionDecision, parameters:dict, effect:Callable[[],Any], epistemic_epoch_provider:Callable[[],str], authority_epoch_provider:Callable[[],str], receipt_count_provider:Callable[[],int]|None=None, idempotency_key:str|None=None, gate:Callable[[],bool]|None=None):
    if not verify_decision(decision):
        raise JointAdmissionRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','unverified-joint-admission-decision')
    if decision.plan_hash!=plan.plan_hash or decision.finding_root!=plan.finding_root:
        raise JointAdmissionRefusal('PLAN_HASH_MISMATCH_REFUSED','decision-plan')
    if decision.disposition!='ADMIT': raise JointAdmissionRefusal(decision.refusal_code or 'COURT_REQUIRED_REFUSED','decision-not-admit')
    mandatory=decision.effect_atomicity in {'EXTERNAL_REVERSIBLE','EXTERNAL_IRREVERSIBLE','NON_ATOMIC'}
    linked={
      'subject_commitment':plan.subject_commitment,'finding_root':plan.finding_root,'transition_proposal_root':plan.transition_proposal_root,
      'plan_hash':plan.plan_hash,'admission_commitment':decision.admission_commitment,
      'epistemic_epoch_root':decision.epistemic_epoch_root,'authority_epoch_root':decision.authority_epoch_root,
      'effect_atomicity':decision.effect_atomicity,'maximum_claim_after_success':plan.maximum_claim_after_success,
      'effect_success_epistemic_standing':'NONE',
    }
    merged=dict(parameters); merged['joint_admission']=linked
    receipt_count_provider = receipt_count_provider or kernel.store.receipt_count
    def protected_effect():
        if mandatory:
            try:
                revalidate(decision,current_epistemic_epoch_root=epistemic_epoch_provider(),current_authority_epoch_root=authority_epoch_provider(),current_receipt_count=receipt_count_provider())
            except JointAdmissionRefusal as e:
                # No external act has run yet: use the kernel's truthful confirmed-non-performance signal.
                raise ExternalEffectNotPerformed(f'{e.code}:{e.detail}')
        return effect()
    user_gate=gate or (lambda:True)
    joint_effect_seal=_mint_joint_effect_seal(plan.op,merged,decision)
    try:
        return kernel.execute(op=plan.op,authority=plan.authority,parameters=merged,gate=user_gate,effect=protected_effect,effect_atomicity=ATOMICITY_ENUM[decision.effect_atomicity],idempotency_key=idempotency_key,jurisdiction=plan.jurisdiction,joint_effect_seal=joint_effect_seal)
    except ExternalEffectNotPerformed as exc:
        # Kernel has already written a truthful ABORT. Surface the constitutional cause at the agent seam.
        msg=str(exc)
        code='EPISTEMIC_AUTHORITY_TOCTOU_REFUSED' if 'EPISTEMIC_AUTHORITY_TOCTOU_REFUSED' in msg else 'COURT_REQUIRED_REFUSED'
        raise JointAdmissionRefusal(code,'effect-boundary-revalidation') from exc

def effect_linkage_receipts(kernel, plan_hash:str):
    out=[]
    for r in kernel.store.all_receipts():
        ja=(r.parameters or {}).get('joint_admission',{})
        if ja.get('plan_hash')==plan_hash: out.append(r)
    return out
