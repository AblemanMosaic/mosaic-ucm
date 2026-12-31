from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path
from typing import Callable, Iterable, Sequence

from ugk.joint_admission.canonical import commitment
from .trust_domains import EvidenceBinding, ThetaModel, control_theta, rank_theta

ASR_BOUNDED_COURT_VERSION = "ASR_BOUNDED_ABLATION_COURT/v1"
ASR_EXACT_COURT_VERSION = "ASR_EXACT_MINIMAL_DECISIVE_COURT/v1"
ASR_BOUNDED = "ASRCheckedBounded"
ASR_EXACT = "ASRVerifiedExact"


class ASRRefusal(ValueError):
    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}:{detail}")


@dataclass(frozen=True)
class SupportEvidence:
    evidence_root: str
    issuer: str
    subject_commitment: str
    method: str
    domain_id: str
    custody_position: str
    standing_ceiling: str
    role_for_transition: str
    time_or_epoch: str = ""
    digest: str = ""

    @property
    def root(self) -> str:
        return commitment("UGK.LEGITIMACY.ASR.SUPPORT.v1", asdict(self))

    def theta_binding(self) -> EvidenceBinding:
        return EvidenceBinding(
            evidence_root=self.evidence_root,
            issuer=self.issuer,
            subject_commitment=self.subject_commitment,
            method=self.method,
            time_or_epoch=self.time_or_epoch,
            domain_id=self.domain_id,
            custody_position=self.custody_position,
            digest=self.digest or self.evidence_root,
        )


@dataclass(frozen=True)
class DefeaterEvidence:
    evidence_root: str
    predicate_root: str
    observability: str
    domain_id: str
    custody_position: str

    @property
    def root(self) -> str:
        return commitment("UGK.LEGITIMACY.ASR.DEFEATER.v1", asdict(self))


@dataclass(frozen=True)
class ProtectedTransitionInput:
    transition_id: str
    subject_commitment: str
    claim_class: str
    requested_standing: str
    constitutional_epoch_root: str
    semantic_court_root: str
    verifier_implementation_root: str
    theta_root: str
    theta_epoch: str
    support_evidence: tuple[SupportEvidence, ...]
    admitted_defeaters: tuple[DefeaterEvidence, ...]
    burden_profile: str
    custody_basis: str

    @property
    def fixed_context_root(self) -> str:
        body = {
            "transition_id": self.transition_id,
            "subject_commitment": self.subject_commitment,
            "claim_class": self.claim_class,
            "requested_standing": self.requested_standing,
            "constitutional_epoch_root": self.constitutional_epoch_root,
            "semantic_court_root": self.semantic_court_root,
            "verifier_implementation_root": self.verifier_implementation_root,
            "theta_root": self.theta_root,
            "theta_epoch": self.theta_epoch,
            "admitted_defeaters": [asdict(x) | {"root": x.root} for x in sorted(self.admitted_defeaters, key=lambda d: d.evidence_root)],
            "burden_profile": self.burden_profile,
            "custody_basis": self.custody_basis,
        }
        return commitment("UGK.LEGITIMACY.ASR.FIXED_CONTEXT.v1", body)

    @property
    def support_basis_root(self) -> str:
        body = [asdict(x) | {"root": x.root} for x in sorted(self.support_evidence, key=lambda e: e.evidence_root)]
        return commitment("UGK.LEGITIMACY.ASR.SUPPORT_BASIS.v1", body)


@dataclass(frozen=True)
class ASREvidenceProposal:
    transition_id: str
    subject_commitment: str
    assessment_root: str
    fixed_context_root: str
    theta_root: str
    check_level: str
    result: str
    standing_ceiling: str
    proposed_receipt_type: str = "ASR_ASSESSMENT_EVIDENCE"
    standing_effect: str = "NONE"
    authority_effect: str = "NONE"

    @property
    def proposal_root(self) -> str:
        return commitment("UGK.LEGITIMACY.ASR.EVIDENCE_PROPOSAL.v1", asdict(self))


@dataclass(frozen=True)
class ASRAssessment:
    transition_id: str
    subject_commitment: str
    requested_standing: str
    fixed_context_root: str
    theta_root: str
    check_level: str
    result: str
    examined_support_basis_root: str
    subject_only_sufficient_route_found: bool
    decisive_set_roots_or_search_commitment: tuple[str, ...]
    minimum_rank_theta_over_decisive_sets: int | None
    examined_subset_count: int
    complete_search: bool
    refusal_code: str | None
    court_version: str
    court_implementation_root: str
    standing_ceiling: str
    standing_effect: str = "NONE"

    @property
    def assessment_root(self) -> str:
        return commitment("UGK.LEGITIMACY.ASR.ASSESSMENT.v1", asdict(self))


class SufficiencyEvaluator:
    """Protocol-like base for an exact-bound standing/sufficiency oracle.

    Concrete evaluators must expose ``implementation_root`` and be callable.  The
    ASR engine refuses a context whose pinned verifier root does not equal this
    root.  This is evidence binding, not a same-process security boundary.
    """
    implementation_root: str

    def __call__(self, subset: tuple[SupportEvidence, ...], inp: ProtectedTransitionInput) -> bool:
        raise NotImplementedError



def _implementation_root() -> str:
    here = Path(__file__)
    theta = here.with_name("trust_domains.py")
    rows = []
    for p in sorted((here, theta), key=lambda x: x.name):
        rows.append({"name": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    return commitment("UGK.LEGITIMACY.ASR.IMPLEMENTATION.v1", rows)


def _validate(inp: ProtectedTransitionInput, theta: ThetaModel, evaluator: SufficiencyEvaluator | None = None) -> None:
    required = {
        "transition_id": inp.transition_id,
        "subject_commitment": inp.subject_commitment,
        "requested_standing": inp.requested_standing,
        "constitutional_epoch_root": inp.constitutional_epoch_root,
        "semantic_court_root": inp.semantic_court_root,
        "verifier_implementation_root": inp.verifier_implementation_root,
        "theta_root": inp.theta_root,
        "theta_epoch": inp.theta_epoch,
        "burden_profile": inp.burden_profile,
        "custody_basis": inp.custody_basis,
    }
    missing = [k for k, v in required.items() if not v]
    if missing:
        raise ASRRefusal("ASR_CONTEXT_NOT_FIXED_REFUSED", ",".join(missing))
    if inp.theta_root != theta.root or inp.theta_epoch != theta.theta_epoch:
        raise ASRRefusal("THETA_DECLARATION_MISSING_REFUSED", "theta-root-or-epoch-mismatch")
    if evaluator is not None:
        root = getattr(evaluator, "implementation_root", "")
        if not root or root != inp.verifier_implementation_root:
            raise ASRRefusal("ASR_CONTEXT_NOT_FIXED_REFUSED", "unbound-sufficiency-verifier")
    roots = [e.evidence_root for e in inp.support_evidence]
    if len(roots) != len(set(roots)):
        raise ASRRefusal("ASR_CONTEXT_NOT_FIXED_REFUSED", "duplicate-support-root")
    if any(e.subject_commitment != inp.subject_commitment for e in inp.support_evidence):
        raise ASRRefusal("SUBJECT_FIBER_MISMATCH_REFUSED", "support-subject")
    if any(not d.evidence_root or not d.predicate_root for d in inp.admitted_defeaters):
        raise ASRRefusal("ASR_DEFEATER_SET_UNPINNED_REFUSED", "defeater-root")


def _subset_root(subset: Sequence[SupportEvidence]) -> str:
    return commitment("UGK.LEGITIMACY.ASR.SUPPORT_SUBSET.v1", [x.root for x in sorted(subset, key=lambda e: e.evidence_root)])


def _subject_controlled(subset: Sequence[SupportEvidence], subject: str, theta: ThetaModel) -> bool:
    return all(control_theta(subject, e.theta_binding(), theta).controlled for e in subset)


def _minimal_decisive_sets(inp: ProtectedTransitionInput, evaluator: SufficiencyEvaluator, max_items: int) -> tuple[list[tuple[SupportEvidence, ...]], int]:
    items = tuple(sorted(inp.support_evidence, key=lambda e: e.evidence_root))
    if len(items) > max_items:
        raise ASRRefusal("ASR_EXACT_REQUIRED_NOT_ESTABLISHED", f"support_count={len(items)}>max_exact={max_items}")
    sufficient: dict[tuple[str, ...], bool] = {}
    subsets_by_key: dict[tuple[str, ...], tuple[SupportEvidence, ...]] = {}
    examined = 0
    for size in range(0, len(items) + 1):
        for subset in combinations(items, size):
            key = tuple(x.evidence_root for x in subset)
            subsets_by_key[key] = subset
            sufficient[key] = bool(evaluator(subset, inp))
            examined += 1
    decisive: list[tuple[SupportEvidence, ...]] = []
    for key, is_sufficient in sufficient.items():
        if not is_sufficient:
            continue
        subset = subsets_by_key[key]
        # Decisive/minimal: no proper subset is sufficient.
        minimal = True
        for r in range(0, len(subset)):
            for proper in combinations(subset, r):
                pkey = tuple(x.evidence_root for x in proper)
                if sufficient.get(pkey, False):
                    minimal = False
                    break
            if not minimal:
                break
        if minimal:
            decisive.append(subset)
    decisive.sort(key=lambda s: (len(s), tuple(x.evidence_root for x in s)))
    return decisive, examined


def evaluate_exact_asr(inp: ProtectedTransitionInput, theta: ThetaModel, evaluator: SufficiencyEvaluator, *, max_exact_items: int = 16) -> ASRAssessment:
    _validate(inp, theta, evaluator)
    try:
        decisive, examined = _minimal_decisive_sets(inp, evaluator, max_exact_items)
    except ASRRefusal as exc:
        return ASRAssessment(
            transition_id=inp.transition_id,
            subject_commitment=inp.subject_commitment,
            requested_standing=inp.requested_standing,
            fixed_context_root=inp.fixed_context_root,
            theta_root=theta.root,
            check_level=ASR_EXACT,
            result="NOT_ESTABLISHED",
            examined_support_basis_root=inp.support_basis_root,
            subject_only_sufficient_route_found=False,
            decisive_set_roots_or_search_commitment=(),
            minimum_rank_theta_over_decisive_sets=None,
            examined_subset_count=0,
            complete_search=False,
            refusal_code=exc.code,
            court_version=ASR_EXACT_COURT_VERSION,
            court_implementation_root=_implementation_root(),
            standing_ceiling="NONE",
        )
    subject_routes = [s for s in decisive if _subject_controlled(s, inp.subject_commitment, theta)]
    roots = tuple(_subset_root(s) for s in decisive)
    ranks = [rank_theta((e.theta_binding() for e in s), theta).rank_theta for s in decisive]
    result = "REFUSE" if subject_routes else "PASS"
    return ASRAssessment(
        transition_id=inp.transition_id,
        subject_commitment=inp.subject_commitment,
        requested_standing=inp.requested_standing,
        fixed_context_root=inp.fixed_context_root,
        theta_root=theta.root,
        check_level=ASR_EXACT,
        result=result,
        examined_support_basis_root=inp.support_basis_root,
        subject_only_sufficient_route_found=bool(subject_routes),
        decisive_set_roots_or_search_commitment=roots,
        minimum_rank_theta_over_decisive_sets=min(ranks) if ranks else None,
        examined_subset_count=examined,
        complete_search=True,
        refusal_code="ASR_SUBJECT_ONLY_SUFFICIENT_ROUTE_REFUSED" if subject_routes else None,
        court_version=ASR_EXACT_COURT_VERSION,
        court_implementation_root=_implementation_root(),
        standing_ceiling="EXACT_FOR_PINNED_FINITE_DOMAIN",
    )


def evaluate_bounded_asr(inp: ProtectedTransitionInput, theta: ThetaModel, evaluator: SufficiencyEvaluator, *, max_subset_size: int = 2) -> ASRAssessment:
    _validate(inp, theta, evaluator)
    items = tuple(sorted(inp.support_evidence, key=lambda e: e.evidence_root))
    max_subset_size = max(0, min(max_subset_size, len(items)))
    examined_subsets: list[tuple[SupportEvidence, ...]] = []
    # Empty-set check catches a verifier that grants the requested standing with no support at all.
    examined_subsets.append(())
    for size in range(1, max_subset_size + 1):
        examined_subsets.extend(combinations(items, size))
    # Also test the complete subject-controlled pool; this catches common quorum laundering cheaply.
    subject_pool = tuple(e for e in items if control_theta(inp.subject_commitment, e.theta_binding(), theta).controlled)
    if subject_pool not in examined_subsets:
        examined_subsets.append(subject_pool)
    found: list[tuple[SupportEvidence, ...]] = []
    seen: set[tuple[str, ...]] = set()
    normalized: list[tuple[SupportEvidence, ...]] = []
    for subset in examined_subsets:
        key = tuple(x.evidence_root for x in subset)
        if key in seen:
            continue
        seen.add(key)
        normalized.append(subset)
        if _subject_controlled(subset, inp.subject_commitment, theta) and bool(evaluator(subset, inp)):
            found.append(subset)
    search_commitment = commitment("UGK.LEGITIMACY.ASR.BOUNDED_SEARCH.v1", {
        "max_subset_size": max_subset_size,
        "examined_subset_roots": [_subset_root(s) for s in normalized],
        "support_basis_root": inp.support_basis_root,
        "fixed_context_root": inp.fixed_context_root,
    })
    return ASRAssessment(
        transition_id=inp.transition_id,
        subject_commitment=inp.subject_commitment,
        requested_standing=inp.requested_standing,
        fixed_context_root=inp.fixed_context_root,
        theta_root=theta.root,
        check_level=ASR_BOUNDED,
        result="REFUSE" if found else "PASS",
        examined_support_basis_root=inp.support_basis_root,
        subject_only_sufficient_route_found=bool(found),
        decisive_set_roots_or_search_commitment=(search_commitment,),
        minimum_rank_theta_over_decisive_sets=None,
        examined_subset_count=len(normalized),
        complete_search=False,
        refusal_code="ASR_SUBJECT_ONLY_SUFFICIENT_ROUTE_REFUSED" if found else None,
        court_version=ASR_BOUNDED_COURT_VERSION,
        court_implementation_root=_implementation_root(),
        standing_ceiling="BOUNDED_CHECK_ONLY",
    )


def require_exact(assessment: ASRAssessment) -> ASRAssessment:
    if assessment.check_level != ASR_EXACT or not assessment.complete_search or assessment.result != "PASS":
        raise ASRRefusal("ASR_EXACT_REQUIRED_NOT_ESTABLISHED", assessment.assessment_root)
    return assessment


def propose_asr_evidence(assessment: ASRAssessment) -> ASREvidenceProposal:
    """Create a zero-standing evidence proposal for later UGK one-chain admission.

    This never mutates standing and never invokes the kernel.  A later governed
    operation may choose to record the proposal as evidence.
    """
    return ASREvidenceProposal(
        transition_id=assessment.transition_id,
        subject_commitment=assessment.subject_commitment,
        assessment_root=assessment.assessment_root,
        fixed_context_root=assessment.fixed_context_root,
        theta_root=assessment.theta_root,
        check_level=assessment.check_level,
        result=assessment.result,
        standing_ceiling=assessment.standing_ceiling,
    )
