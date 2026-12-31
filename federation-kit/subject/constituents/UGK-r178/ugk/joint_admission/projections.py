from __future__ import annotations
from .types import ProjectionEnvelope, EpistemicPosition, AuthorityPosition, JointAdmissionDecision, VerifiedFrontier
from .canonical import commitment
from .verification import verify_epistemic_chain, verify_authority, verify_frontier, verify_decision
from .projection_court import finalize_projection, MANDATORY_OMISSIONS

class ProjectionRefusal(Exception):
    def __init__(self, code, detail=''): self.code=code; self.detail=detail; super().__init__(f'{code}:{detail}')

def _loss(loss, projection_type):
    if not isinstance(loss,dict) or 'omitted_dimensions' not in loss:
        raise ProjectionRefusal('PROJECTION_LOSS_UNDECLARED_REFUSED','loss')
    out=dict(loss)
    dims=out.get('omitted_dimensions')
    if not isinstance(dims,(list,tuple)):
        raise ProjectionRefusal('PROJECTION_LOSS_UNDECLARED_REFUSED','omitted-dimensions')
    out['omitted_dimensions']=sorted(set(str(x) for x in dims) | set(MANDATORY_OMISSIONS[projection_type]))
    out['omission_is_declared']=True
    return out

def _verified(epistemic, authority=None):
    if not verify_epistemic_chain(epistemic):
        raise ProjectionRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','epistemic-source')
    if authority is not None and not verify_authority(authority):
        raise ProjectionRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','authority-source')


def _kernel_source_root(kernel):
    snap=kernel.snapshot_fast()
    body={k:snap.get(k) for k in ('governance_status','law_hash','schema_hash','legend_hash','receipt_count','stream_hash','dimension_id')}
    return commitment('UGK.T3.KERNEL_SITUATION_SOURCE.v1',body)

def project_esa(kernel, epistemic:EpistemicPosition, *, projection_loss:dict) -> ProjectionEnvelope:
    """Derived ESA projection over the existing kernel-native ESA self-check surface.

    This does not store ESA state.  It combines a freshly verified semantic
    position with the existing ugk.core.esa self-check report at point of use.
    """
    _verified(epistemic)
    loss=_loss(projection_loss,'ESA')
    from ugk.core.esa import run_selfcheck
    report=run_selfcheck(kernel)
    kernel_source_root=_kernel_source_root(kernel)
    payload={
        'epistemic_state':epistemic.state,
        'floor':epistemic.floor,
        'ceiling':epistemic.ceiling,
        'custody_rank':epistemic.custody_rank,
        'defeaters_observable':epistemic.defeaters_observable,
        'qualifiers':list(epistemic.qualifiers),
        'maximum_claim':epistemic.maximum_claim,
        'kernel_esa_selfcheck':{
            'caps_checked':report.caps_checked,
            'caps_passed':report.caps_passed,
            'caps_failed':report.caps_failed,
            'results':dict(report.results),
            'failures':list(report.failures),
            'overall':report.overall,
        },
    }
    env=ProjectionEnvelope('ESA',epistemic.subject_commitment,(epistemic.root,kernel_source_root),payload,loss,epistemic.ceiling,'NONE')
    env,_=finalize_projection(env,epistemic=epistemic)
    return env

def project_srsa(kernel, epistemic:EpistemicPosition, authority:AuthorityPosition, *, projection_loss:dict) -> ProjectionEnvelope:
    """Derived SRSA projection extending the canonical kernel SRSA vector."""
    _verified(epistemic,authority)
    loss=_loss(projection_loss,'SRSA')
    from ugk.core.srsa import srsa_vector
    base=srsa_vector(kernel)
    kernel_source_root=_kernel_source_root(kernel)
    payload={
        'reliance_axes':base,
        'epistemic_state':epistemic.state,
        'epistemic_ceiling':epistemic.ceiling,
        'authority_fresh':authority.fresh,
        'authority_authorized':authority.authorized,
        'authority_effect_ceiling':authority.effect_ceiling,
        'authority_revocation_observable':authority.revocation_observable,
    }
    env=ProjectionEnvelope('SRSA',epistemic.subject_commitment,(epistemic.root,authority.root,kernel_source_root),payload,loss,epistemic.ceiling,authority.effect_ceiling if authority.authorized else 'NONE')
    env,_=finalize_projection(env,epistemic=epistemic,authority=authority)
    return env

def explain_next(epistemic:EpistemicPosition, authority:AuthorityPosition, decision:JointAdmissionDecision, frontier:VerifiedFrontier, *, projection_loss:dict) -> ProjectionEnvelope:
    """Project lawful next moves only from a verified Turn-2 frontier."""
    _verified(epistemic,authority)
    if not verify_frontier(frontier):
        raise ProjectionRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','frontier-source')
    if not verify_decision(decision):
        raise ProjectionRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','decision-source')
    if len({epistemic.subject_commitment,authority.subject_commitment,decision.subject_commitment,frontier.subject_commitment}) != 1:
        raise ProjectionRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','projection-subject')
    loss=_loss(projection_loss,'EXPLAIN_NEXT')
    # Preserve upstream projection loss rather than allowing this projection to hide it.
    loss=dict(loss)
    loss['upstream_frontier_loss']=dict(frontier.projection_loss)
    payload={
        'semantic_transition_candidates':list(frontier.lawful_next_transition_ids),
        'obstruction_classes':list(frontier.obstruction_classes),
        'frontier_context_drift':frontier.context_drift,
        'frontier_epoch':frontier.current_epoch,
        'joint_disposition':decision.disposition,
        'quadrant':decision.quadrant,
        'continuation':decision.continuation,
        'required_court':decision.required_court,
        'effect_class_ceiling':decision.effect_class_ceiling,
        'maximum_claim_after_success':decision.maximum_claim,
        'explicit_nonclaim':'EFFECT_SUCCESS_HAS_ZERO_EPISTEMIC_MINT_STANDING',
    }
    env=ProjectionEnvelope('EXPLAIN_NEXT',epistemic.subject_commitment,(epistemic.root,authority.root,decision.admission_commitment,frontier.root),payload,loss,epistemic.ceiling,authority.effect_ceiling if authority.authorized else 'NONE')
    env,_=finalize_projection(env,epistemic=epistemic,authority=authority,decision=decision,frontier=frontier)
    return env
