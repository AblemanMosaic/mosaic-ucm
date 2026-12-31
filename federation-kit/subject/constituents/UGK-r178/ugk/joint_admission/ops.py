from __future__ import annotations
from dataclasses import asdict
from typing import Mapping, Any
from .seal import _mint_governed_execution_seal
from .bridge import verify_transition_proposal
from .verification import verify_epistemic
from .types import AuthorityGrant, AuthorityDefeater, EpistemicPosition
from .constants import TURN2_SEMANTIC_IMPLEMENTATION_ROOT, TURN2_REALIZED_COURT_REGISTRY_COMMITMENT


def _execute_record(kernel, op:str, authority:str, parameters:dict, gate):
    seal=_mint_governed_execution_seal(op,parameters)
    return kernel.execute(op=op,authority=authority,parameters=parameters,gate=gate,governed_execution_seal=seal)

def record_semantic_transition(kernel, *, authority:str, subject_commitment:str, proposal:Mapping[str,Any], epistemic:EpistemicPosition, claim_id:str) -> Any:
    """Admit an exact verified Turn-2 semantic finding onto the existing UGK receipt chain.

    The caller does not supply the awarded standing or a claimed UGK chain root.
    The transition body is derived from the verified semantic position, while the
    kernel receipt itself supplies the authoritative UGK parent linkage.
    """
    proot=verify_transition_proposal(proposal,expected_subject=subject_commitment)
    froot=epistemic.semantic_finding_root
    if not verify_epistemic(epistemic):
        from ugk.kernel import GateRefusal
        raise GateRefusal('UNNAMED_STANDING_TRANSFER_REFUSED')
    if epistemic.subject_commitment!=subject_commitment or epistemic.semantic_finding_root!=froot:
        from ugk.kernel import GateRefusal
        raise GateRefusal('SUBJECT_FIBER_MISMATCH_REFUSED')
    receipts=kernel.store.all_receipts()
    ugk_prior_receipt_hash=getattr(receipts[-1],'h_r','') if receipts else ''
    transition={
        'subject_commitment':subject_commitment,
        'claim_id':claim_id,
        'admitted_floor':epistemic.floor,
        'admitted_ceiling':epistemic.ceiling,
        'epistemic_state':epistemic.state,
        'maximum_claim':epistemic.maximum_claim,
        'source_finding_root':froot,
        'source_standing_projection_root':epistemic.projection_root,
        'source_transition_proposal_root':epistemic.transition_proposal_root,
        'source_semantic_prior_root':proposal.get('expected_prior_receipt_root'),
        'source_semantic_epoch_root':epistemic.epoch_root,
        'court_version':epistemic.source_court_version,
        'court_implementation_commitment':TURN2_SEMANTIC_IMPLEMENTATION_ROOT,
        'court_registry_commitment':TURN2_REALIZED_COURT_REGISTRY_COMMITMENT,
        'custody_rank':epistemic.custody_rank,
        'defeaters_observable':epistemic.defeaters_observable,
        'qualifiers':list(epistemic.qualifiers),
        'burden_profile':epistemic.burden_profile,
        'standing_effect':'BOUNDED_BY_COURT',
        'authority_effect':'NONE',
        'ugk_prior_receipt_hash':ugk_prior_receipt_hash,
    }
    params={'joint_record':transition,'transition_proposal_root':proot}
    return _execute_record(kernel,'semantic_transition_record',authority,params,lambda: True)

def record_authority_grant(kernel, *, authority:str, grant:AuthorityGrant):
    p={'joint_record':asdict(grant)}
    return _execute_record(kernel,'authority_grant_record',authority,p,lambda: grant.grantee!='' and bool(grant.allowed_ops))

def record_authority_defeater(kernel, *, authority:str, defeater:AuthorityDefeater):
    p={'joint_record':asdict(defeater)}
    return _execute_record(kernel,'authority_defeater_record',authority,p,lambda: True)

def record_authority_petition(kernel, *, authority:str, subject_commitment:str, finding_root:str, plan_hash:str, requested_op:str, reason:str):
    rec={'subject_commitment':subject_commitment,'finding_root':finding_root,'plan_hash':plan_hash,'requested_op':requested_op,'reason':reason,'standing_effect':'NONE','authority_effect':'NONE'}
    p={'joint_record':rec}
    return _execute_record(kernel,'authority_petition_record',authority,p,lambda: bool(reason))
