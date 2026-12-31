from __future__ import annotations

from dataclasses import asdict, dataclass
from ugk.joint_admission.canonical import commitment

ERA_BOUNDARY_COURT_VERSION = "ERA_BOUNDARY_CLASSIFICATION_COURT/v1"


class EraRefusal(ValueError):
    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}:{detail}")


@dataclass(frozen=True)
class EraRecord:
    era_id: str
    constitutional_order_root: str
    remainder_root: str
    recognition_basis_root: str

    @property
    def era_root(self) -> str:
        return commitment("UGK.LEGITIMACY.ERA.v1", asdict(self))


@dataclass(frozen=True)
class RefoundingProposal:
    prior_era_root: str
    proposed_era: EraRecord
    proposal_basis_roots: tuple[str, ...]
    reason: str
    ordinary_amendment_eligible: bool = False
    standing_effect: str = "NONE"

    @property
    def proposal_root(self) -> str:
        return commitment("UGK.LEGITIMACY.REFOUNDING_PROPOSAL.v1", {
            "prior_era_root": self.prior_era_root,
            "proposed_era_root": self.proposed_era.era_root,
            "proposal_basis_roots": list(self.proposal_basis_roots),
            "reason": self.reason,
            "ordinary_amendment_eligible": self.ordinary_amendment_eligible,
            "standing_effect": self.standing_effect,
        })


@dataclass(frozen=True)
class EraClassification:
    disposition: str
    current_era_root: str
    proposed_era_root: str
    requested_kind: str
    refusal_code: str | None
    court_version: str = ERA_BOUNDARY_COURT_VERSION
    standing_effect: str = "NONE"

    @property
    def assessment_root(self) -> str:
        return commitment("UGK.LEGITIMACY.ERA_CLASSIFICATION.v1", asdict(self))


def classify_era_transition(current: EraRecord, proposed: EraRecord, *, requested_kind: str) -> EraClassification:
    same_era = current.era_root == proposed.era_root
    if requested_kind == "ordinary":
        if same_era:
            return EraClassification("INTRA_ERA_ORDINARY", current.era_root, proposed.era_root, requested_kind, None)
        return EraClassification("REFUSE", current.era_root, proposed.era_root, requested_kind, "REFOUNDING_LAUNDERED_AS_AMENDMENT_REFUSED")
    if requested_kind == "refounding":
        if same_era:
            return EraClassification("REFUSE", current.era_root, proposed.era_root, requested_kind, "REFOUNDING_LAUNDERED_AS_AMENDMENT_REFUSED")
        if not proposed.remainder_root or not proposed.recognition_basis_root:
            return EraClassification("REFUSE", current.era_root, proposed.era_root, requested_kind, "ERA_REMAINDER_UNDECLARED_REFUSED")
        return EraClassification("PROPOSED_REFOUNDING_ZERO_STANDING", current.era_root, proposed.era_root, requested_kind, None)
    raise EraRefusal("REFOUNDING_LAUNDERED_AS_AMENDMENT_REFUSED", f"unsupported-kind:{requested_kind}")


def propose_refounding(current: EraRecord, proposed: EraRecord, *, proposal_basis_roots: tuple[str, ...], reason: str) -> RefoundingProposal:
    classification = classify_era_transition(current, proposed, requested_kind="refounding")
    if classification.disposition != "PROPOSED_REFOUNDING_ZERO_STANDING":
        raise EraRefusal(classification.refusal_code or "REFOUNDING_LAUNDERED_AS_AMENDMENT_REFUSED", classification.disposition)
    return RefoundingProposal(current.era_root, proposed, proposal_basis_roots, reason)
