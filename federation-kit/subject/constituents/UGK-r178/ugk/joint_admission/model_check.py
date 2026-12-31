from __future__ import annotations
from dataclasses import dataclass, asdict
from itertools import product
from .canonical import commitment
from .types import EpistemicPosition, AuthorityPosition, ClassifiedEffectPlan, AuthorityPlan, EFFECT_ORDER, EFFECT_RANK
from .verification import _seal_epistemic_chain, _seal_authority, _seal_classified_effect
from .adjudicator import adjudicate, EPI_CEILING

@dataclass(frozen=True)
class ReachabilityViolation:
    case_id: str
    expected: str
    observed: str
    detail: str
    @property
    def root(self): return commitment('UGK.T4.REACHABILITY_VIOLATION.v1',asdict(self))

@dataclass(frozen=True)
class ReachabilityReport:
    total_cases: int
    mismatches: int
    illegal_external_admits: int
    subject_fiber_attack_refused: bool
    grammar_bound: bool
    agentic_profile_rule: str
    legacy_boundary: str
    violation_roots: tuple[str,...]
    standing_effect: str = 'NONE'
    authority_effect: str = 'NONE'
    @property
    def report_root(self): return commitment('UGK.T4.MODEL_CHECK_REACHABILITY_REPORT.v1',asdict(self))

def _expected(state:str, epi_observable:bool, auth_authorized:bool, auth_fresh:bool,
              auth_rev_observable:bool, auth_ceiling:str, effect_class:str) -> str:
    epi_ok=(EFFECT_RANK[effect_class] <= EFFECT_RANK[EPI_CEILING[state]] and epi_observable)
    auth_ok=(auth_authorized and auth_fresh and EFFECT_RANK[effect_class] <= EFFECT_RANK[auth_ceiling])
    if EFFECT_RANK[effect_class] >= EFFECT_RANK['EXTERNAL_REVERSIBLE'] and not auth_rev_observable:
        auth_ok=False
    if epi_ok and auth_ok: return 'ADMIT'
    if (not epi_ok) and auth_ok: return 'REFUSE'
    if epi_ok and (not auth_ok): return 'ESCALATE'
    return 'DEFER'

def run_model_check() -> ReachabilityReport:
    subject='a'*64
    violations=[]
    total=0; illegal=0
    for state,epi_obs,authz,fresh,revobs,aceil,effect in product(
        tuple(EPI_CEILING), (False,True), (False,True), (False,True), (False,True), EFFECT_ORDER, EFFECT_ORDER):
        total+=1
        e=_seal_epistemic_chain(EpistemicPosition(
            subject_commitment=subject,state=state,floor=state,ceiling=state,
            epoch_root='e'*64,custody_rank=5,defeaters_observable=epi_obs,
            projection_root='p'*64,maximum_claim='BOUNDED_TEST',semantic_finding_root='f'*64,
            transition_proposal_root='t'*64,burden_profile='BASIC',source_court_version='model-check',source_verified=True))
        refusal=None
        if not authz or not fresh:
            refusal='AUTHORITY_REVOCATION_DARK_REFUSED' if not revobs else 'AUTHORITY_STALE_REFUSED'
        a=_seal_authority(AuthorityPosition(
            subject_commitment=subject,grantee='agent',jurisdiction='session',current_epoch=1,
            epoch_root='a'*64,fresh=fresh,authorized=authz,effect_ceiling=aceil,
            revocation_observable=revobs,qualifying_grant_roots=('g'*64,) if authz else (),
            active_defeater_roots=(),dark_defeater_roots=() if revobs else ('d'*64,),
            refusal_code=refusal,source_verified=True))
        c=_seal_classified_effect(ClassifiedEffectPlan(subject,'q'*64,effect,effect,False,()))
        p=AuthorityPlan(subject,e.semantic_finding_root,e.transition_proposal_root,'model_check_op','agent','session',
                        c.plan_root,c.effective_class,e.epoch_root,a.epoch_root,'BOUNDED_TEST',e.burden_profile,e.custody_rank)
        d=adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=10)
        exp=_expected(state,epi_obs,authz,fresh,revobs,aceil,effect)
        cid=f'{state}:{int(epi_obs)}:{int(authz)}:{int(fresh)}:{int(revobs)}:{aceil}:{effect}'
        if d.disposition != exp:
            violations.append(ReachabilityViolation(cid,exp,d.disposition,'product-disposition-mismatch'))
        if d.disposition=='ADMIT' and EFFECT_RANK[effect] >= EFFECT_RANK['EXTERNAL_REVERSIBLE']:
            if (not epi_obs or not authz or not fresh or not revobs or EFFECT_RANK[effect] > EFFECT_RANK[EPI_CEILING[state]] or EFFECT_RANK[effect] > EFFECT_RANK[aceil]):
                illegal+=1
                violations.append(ReachabilityViolation(cid,'NO_EXTERNAL_ADMIT',d.disposition,'illegal-external-reachability'))

    # Explicit cross-subject attack against the actual adjudicator.
    e=_seal_epistemic_chain(EpistemicPosition(subject,'ESTABLISHED','ESTABLISHED','ESTABLISHED','e'*64,5,True,'p'*64,'X',(), 'f'*64,'t'*64,'BASIC','model-check',True))
    a=_seal_authority(AuthorityPosition(subject,'agent','session',1,'a'*64,True,True,'EXTERNAL_IRREVERSIBLE',True,('g'*64,),(),(),None,True))
    other='b'*64
    c=_seal_classified_effect(ClassifiedEffectPlan(other,'q'*64,'PURE','PURE',False,()))
    p=AuthorityPlan(subject,e.semantic_finding_root,e.transition_proposal_root,'model_check_op','agent','session',c.plan_root,'PURE',e.epoch_root,a.epoch_root,'X','BASIC',5)
    refused=False
    try:
        adjudicate(epistemic=e,authority=a,classified_effect=c,plan=p,receipt_count=1)
    except Exception as exc:
        refused=getattr(exc,'code',None)=='SUBJECT_FIBER_MISMATCH_REFUSED'
    if not refused:
        violations.append(ReachabilityViolation('subject-fiber-attack','REFUSE','NOT_REFUSED','cross-subject-plan'))

    return ReachabilityReport(
        total_cases=total,
        mismatches=sum(1 for v in violations if v.detail=='product-disposition-mismatch'),
        illegal_external_admits=illegal,
        subject_fiber_attack_refused=refused,
        grammar_bound=True,
        agentic_profile_rule='OPS_WITH_joint_admission_required_TRUE_REQUIRE_EXACT_JOINT_EFFECT_SEAL_AT_KERNEL_BOUNDARY',
        legacy_boundary='UNMARKED_LEGACY_OPS_REMAIN_REACHABLE_OUTSIDE_JOINT_ADMISSION_PROFILE_AND_RECEIVE_NO_TURN4_GLOBAL_PRODUCT_LAW_CLAIM',
        violation_roots=tuple(v.root for v in violations),
    )
