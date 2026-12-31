from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any, Mapping
from .canonical import commitment

EFFECT_ORDER = ("PURE","STORE_LOCAL","EXTERNAL_REVERSIBLE","EXTERNAL_IRREVERSIBLE","NON_ATOMIC")
EFFECT_RANK = {x:i for i,x in enumerate(EFFECT_ORDER)}
EPISTEMIC_STATES = ("DARK","UNKNOWN","SPECULATIVE","SUPPORTED","ESTABLISHED","STALE","CONTESTED","SUSPENDED")

@dataclass(frozen=True)
class EpistemicPosition:
    subject_commitment: str
    state: str
    floor: str
    ceiling: str
    epoch_root: str
    custody_rank: int
    defeaters_observable: bool = True
    projection_root: str = ""
    maximum_claim: str = ""
    qualifiers: tuple[str,...] = ()
    semantic_finding_root: str = ""
    transition_proposal_root: str = ""
    burden_profile: str = ""
    source_court_version: str = ""
    source_verified: bool = False
    _verification_seal: object | None = None
    @property
    def root(self):
        body=asdict(self); body.pop('_verification_seal',None)
        return commitment('UGK.T3.EPISTEMIC_POSITION.v1', body)

@dataclass(frozen=True)
class AuthorityGrant:
    grant_id: str
    subject_commitment: str
    grantee: str
    jurisdiction: str
    allowed_ops: tuple[str,...]
    effect_ceiling: str
    issued_epoch: int
    expires_epoch: int | None
    revocation_predicate_commitment: str
    revocation_observable: bool
    @property
    def root(self): return commitment('UGK.T3.AUTHORITY_GRANT.v1', asdict(self))

@dataclass(frozen=True)
class AuthorityDefeater:
    grant_id: str
    predicate_commitment: str
    active: bool
    observable: bool
    observed_epoch: int
    @property
    def root(self): return commitment('UGK.T3.AUTHORITY_DEFEATER.v1', asdict(self))

@dataclass(frozen=True)
class AuthorityPosition:
    subject_commitment: str
    grantee: str
    jurisdiction: str
    current_epoch: int
    epoch_root: str
    fresh: bool
    authorized: bool
    effect_ceiling: str
    revocation_observable: bool
    qualifying_grant_roots: tuple[str,...]
    active_defeater_roots: tuple[str,...]
    dark_defeater_roots: tuple[str,...]
    refusal_code: str | None = None
    source_verified: bool = False
    _verification_seal: object | None = None
    @property
    def root(self):
        body=asdict(self); body.pop('_verification_seal',None)
        return commitment('UGK.T3.AUTHORITY_POSITION.v1', body)

@dataclass(frozen=True)
class EffectStep:
    step_id: str
    op: str
    effect_atomicity: str
    observable_channels: tuple[str,...] = ()
    @property
    def root(self): return commitment('UGK.T3.EFFECT_STEP.v1', asdict(self))

@dataclass(frozen=True)
class CompositionCourtResult:
    court_id: str
    court_version: str
    implementation_commitment: str
    certified_effect_class: str
    emergent_hazards_checked: bool
    hazards: tuple[str,...] = ()
    @property
    def root(self): return commitment('UGK.T3.EFFECT_COMPOSITION_COURT_RESULT.v1', asdict(self))

@dataclass(frozen=True)
class EffectPlan:
    subject_commitment: str
    steps: tuple[EffectStep,...]
    composition_court: CompositionCourtResult | None = None
    @property
    def plan_root(self): return commitment('UGK.T3.EFFECT_PLAN.v1', asdict(self))

@dataclass(frozen=True)
class ClassifiedEffectPlan:
    subject_commitment: str
    plan_root: str
    conservative_join: str
    effective_class: str
    composition_reviewed: bool
    hazards: tuple[str,...]
    _verification_seal: object | None = None
    @property
    def root(self):
        body=asdict(self); body.pop('_verification_seal',None)
        return commitment('UGK.T3.CLASSIFIED_EFFECT_PLAN.v1', body)

@dataclass(frozen=True)
class AuthorityPlan:
    subject_commitment: str
    finding_root: str
    transition_proposal_root: str
    op: str
    authority: str
    jurisdiction: str
    effect_plan_root: str
    effect_atomicity: str
    semantic_epoch_root: str
    authority_epoch_root: str
    maximum_claim_after_success: str
    burden_profile: str
    custody_rank: int
    petition_state: str = "NOT_REQUIRED"
    @property
    def plan_hash(self): return commitment('UGK.T3.AUTHORITY_PLAN.v1', asdict(self))

@dataclass(frozen=True)
class JointAdmissionDecision:
    subject_commitment: str
    disposition: str
    quadrant: str
    required_court: str | None
    effect_class_ceiling: str | None
    maximum_claim: str
    continuation: str | None
    refusal_code: str | None
    plan_hash: str
    finding_root: str
    transition_proposal_root: str
    epistemic_epoch_root: str
    authority_epoch_root: str
    grammar_commitment: str
    court_version_roots: tuple[str,...]
    admission_sequence_basis: int
    validity_window_receipts: int
    effect_atomicity: str
    burden_profile: str
    custody_rank: int
    _verification_seal: object | None = None
    @property
    def admission_commitment(self):
        body=asdict(self); body.pop('_verification_seal',None)
        return commitment('UGK.T3.JOINT_ADMISSION.v1', body)


@dataclass(frozen=True)
class VerifiedFrontier:
    subject_commitment: str
    grammar_commitment: str
    current_epoch: int
    receipt_chain_root: str
    active_claim_roots: tuple[str,...]
    candidate_claim_roots: tuple[str,...]
    branch_roots: tuple[str,...]
    obstruction_classes: tuple[str,...]
    lawful_next_transition_ids: tuple[str,...]
    projection_loss: Mapping[str,Any]
    context_drift: bool
    source_frontier_root: str
    source_verified: bool = False
    _verification_seal: object | None = None
    @property
    def root(self):
        return commitment('UGK.T3.VERIFIED_FRONTIER.v1', {
            'subject_commitment':self.subject_commitment,
            'grammar_commitment':self.grammar_commitment,
            'current_epoch':self.current_epoch,
            'receipt_chain_root':self.receipt_chain_root,
            'active_claim_roots':list(self.active_claim_roots),
            'candidate_claim_roots':list(self.candidate_claim_roots),
            'branch_roots':list(self.branch_roots),
            'obstruction_classes':list(self.obstruction_classes),
            'lawful_next_transition_ids':list(self.lawful_next_transition_ids),
            'projection_loss':dict(self.projection_loss),
            'context_drift':self.context_drift,
            'source_frontier_root':self.source_frontier_root,
            'source_verified':self.source_verified,
        })

@dataclass(frozen=True)
class ProjectionEnvelope:
    projection_type: str
    subject_commitment: str
    source_roots: tuple[str,...]
    payload: Mapping[str,Any]
    projection_loss: Mapping[str,Any]
    maximum_standing: str
    authority_scope: str
    _verification_seal: object | None = None
    @property
    def projection_root(self):
        body=asdict(self); body.pop('_verification_seal',None)
        return commitment('UGK.T3.DERIVED_PROJECTION.v1', body)
