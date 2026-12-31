from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Mapping, Any
from .canonical import commitment
from .types import ProjectionEnvelope, EpistemicPosition, AuthorityPosition, JointAdmissionDecision, VerifiedFrontier
from .verification import verify_epistemic_chain, verify_authority, verify_decision, verify_frontier, _seal_projection

MANDATORY_OMISSIONS = {
    'ESA': frozenset({'claim_bodies','dependency_graph','branch_bodies','court_bodies','authority_details'}),
    'SRSA': frozenset({'claim_bodies','dependency_graph','branch_bodies','court_bodies','semantic_detail'}),
    'EXPLAIN_NEXT': frozenset({'claim_bodies','branch_bodies','court_bodies','effect_implementation_detail'}),
}

class ProjectionCourtRefusal(Exception):
    def __init__(self, code:str, detail:str=''):
        self.code=code; self.detail=detail
        super().__init__(f'{code}:{detail}')

@dataclass(frozen=True)
class ProjectionAuditReport:
    projection_type: str
    subject_commitment: str
    source_roots: tuple[str,...]
    projection_root: str
    no_inflation: bool
    declared_loss: bool
    mandatory_omissions_present: bool
    authority_scope_bounded: bool
    standing_ceiling_bound: str
    standing_effect: str = 'NONE'
    authority_effect: str = 'NONE'
    @property
    def audit_root(self):
        return commitment('UGK.T4.PROJECTION_AUDIT_REPORT.v1', asdict(self))

def _loss_set(env:ProjectionEnvelope) -> set[str]:
    loss=env.projection_loss
    if not isinstance(loss, Mapping):
        raise ProjectionCourtRefusal('PROJECTION_LOSS_UNDECLARED_REFUSED','loss-not-mapping')
    dims=loss.get('omitted_dimensions')
    if not isinstance(dims,(list,tuple)):
        raise ProjectionCourtRefusal('PROJECTION_LOSS_UNDECLARED_REFUSED','omitted-dimensions')
    return {str(x) for x in dims}

def audit_projection(env:ProjectionEnvelope, *, epistemic:EpistemicPosition,
                     authority:AuthorityPosition|None=None,
                     decision:JointAdmissionDecision|None=None,
                     frontier:VerifiedFrontier|None=None) -> ProjectionAuditReport:
    if env.projection_type not in MANDATORY_OMISSIONS:
        raise ProjectionCourtRefusal('PROJECTION_STANDING_INFLATION_REFUSED','unknown-projection-type')
    if not verify_epistemic_chain(epistemic):
        raise ProjectionCourtRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','epistemic-source')
    if env.subject_commitment != epistemic.subject_commitment or epistemic.root not in env.source_roots:
        raise ProjectionCourtRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','epistemic-source-link')
    if env.maximum_standing != epistemic.ceiling:
        raise ProjectionCourtRefusal('PROJECTION_STANDING_INFLATION_REFUSED','standing-ceiling')

    expected_authority='NONE'
    if authority is not None:
        if not verify_authority(authority):
            raise ProjectionCourtRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','authority-source')
        if authority.subject_commitment != env.subject_commitment or authority.root not in env.source_roots:
            raise ProjectionCourtRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','authority-source-link')
        expected_authority=authority.effect_ceiling if authority.authorized else 'NONE'
    if env.authority_scope != expected_authority:
        raise ProjectionCourtRefusal('PROJECTION_STANDING_INFLATION_REFUSED','authority-scope')

    if decision is not None:
        if not verify_decision(decision) or decision.admission_commitment not in env.source_roots:
            raise ProjectionCourtRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','decision-source')
        if decision.subject_commitment != env.subject_commitment:
            raise ProjectionCourtRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','decision-subject')
        if env.projection_type=='EXPLAIN_NEXT' and env.payload.get('maximum_claim_after_success') != decision.maximum_claim:
            raise ProjectionCourtRefusal('PROJECTION_STANDING_INFLATION_REFUSED','maximum-claim')
    if frontier is not None:
        if not verify_frontier(frontier) or frontier.root not in env.source_roots:
            raise ProjectionCourtRefusal('UNNAMED_STANDING_TRANSFER_REFUSED','frontier-source')
        if frontier.subject_commitment != env.subject_commitment:
            raise ProjectionCourtRefusal('SUBJECT_FIBER_MISMATCH_REFUSED','frontier-subject')
        if env.projection_type=='EXPLAIN_NEXT':
            if dict(env.projection_loss).get('upstream_frontier_loss') != dict(frontier.projection_loss):
                raise ProjectionCourtRefusal('PROJECTION_LOSS_UNDECLARED_REFUSED','upstream-frontier-loss')

    dims=_loss_set(env)
    missing=MANDATORY_OMISSIONS[env.projection_type]-dims
    if missing:
        raise ProjectionCourtRefusal('PROJECTION_LOSS_UNDECLARED_REFUSED','missing:'+','.join(sorted(missing)))

    # Type-specific no-inflation checks over claims that appear in the projection.
    if env.projection_type=='ESA':
        if env.payload.get('ceiling') != epistemic.ceiling or env.payload.get('maximum_claim') != epistemic.maximum_claim:
            raise ProjectionCourtRefusal('PROJECTION_STANDING_INFLATION_REFUSED','esa-payload')
    elif env.projection_type=='SRSA':
        if env.payload.get('epistemic_ceiling') != epistemic.ceiling:
            raise ProjectionCourtRefusal('PROJECTION_STANDING_INFLATION_REFUSED','srsa-payload')
        if authority is None or env.payload.get('authority_effect_ceiling') != authority.effect_ceiling:
            raise ProjectionCourtRefusal('PROJECTION_STANDING_INFLATION_REFUSED','srsa-authority')
    elif env.projection_type=='EXPLAIN_NEXT':
        if env.payload.get('explicit_nonclaim') != 'EFFECT_SUCCESS_HAS_ZERO_EPISTEMIC_MINT_STANDING':
            raise ProjectionCourtRefusal('EFFECT_SUCCESS_STANDING_LAUNDERING_REFUSED','explain-next-nonclaim')

    return ProjectionAuditReport(
        projection_type=env.projection_type,
        subject_commitment=env.subject_commitment,
        source_roots=env.source_roots,
        projection_root=env.projection_root,
        no_inflation=True,
        declared_loss=True,
        mandatory_omissions_present=True,
        authority_scope_bounded=True,
        standing_ceiling_bound=epistemic.ceiling,
    )

def finalize_projection(env:ProjectionEnvelope, **sources) -> tuple[ProjectionEnvelope, ProjectionAuditReport]:
    report=audit_projection(env, **sources)
    return _seal_projection(env), report
