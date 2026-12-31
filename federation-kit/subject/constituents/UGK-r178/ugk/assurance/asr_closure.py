from __future__ import annotations

from dataclasses import asdict, dataclass
from ugk.joint_admission.canonical import commitment

ASR_CLOSURE_CONJUNCTS = (
    "ASR",
    "ANTECEDENCE",
    "NONRETROACTIVITY",
    "GOVERNED_AMENDMENT",
    "CONGRUENCE",
    "PROVENANCE",
)
ASR_CLOSURE_COURT_VERSION = "ASR_CLOSURE_COURT/v1"


class ASRClosureRefusal(ValueError):
    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}:{detail}")


@dataclass(frozen=True)
class ClosurePremise:
    conjunct_id: str
    established: bool
    evidence_root: str
    epoch_root: str
    source_court: str

    @property
    def root(self) -> str:
        return commitment("UGK.LEGITIMACY.ASR_CLOSURE.PREMISE.v1", asdict(self))


@dataclass(frozen=True)
class ASRClosureAssessment:
    epoch_root: str
    result: str
    premise_roots: tuple[str, ...]
    missing_or_unestablished: tuple[str, ...]
    court_version: str = ASR_CLOSURE_COURT_VERSION
    standing_effect: str = "NONE"

    @property
    def assessment_root(self) -> str:
        return commitment("UGK.LEGITIMACY.ASR_CLOSURE.ASSESSMENT.v1", asdict(self))


def evaluate_asr_closure(premises: tuple[ClosurePremise, ...], *, epoch_root: str) -> ASRClosureAssessment:
    by_id = {p.conjunct_id: p for p in premises}
    if len(by_id) != len(premises):
        raise ASRClosureRefusal("ASR_CLOSURE_CONJUNCT_MISSING_REFUSED", "duplicate-conjunct")
    invalid_epoch = [p.conjunct_id for p in premises if p.epoch_root != epoch_root]
    if invalid_epoch:
        raise ASRClosureRefusal("ASR_CONTEXT_NOT_FIXED_REFUSED", "epoch:" + ",".join(sorted(invalid_epoch)))
    missing = [cid for cid in ASR_CLOSURE_CONJUNCTS if cid not in by_id or not by_id[cid].established]
    return ASRClosureAssessment(
        epoch_root=epoch_root,
        result="PASS" if not missing else "REFUSE",
        premise_roots=tuple(by_id[cid].root for cid in ASR_CLOSURE_CONJUNCTS if cid in by_id),
        missing_or_unestablished=tuple(missing),
    )
