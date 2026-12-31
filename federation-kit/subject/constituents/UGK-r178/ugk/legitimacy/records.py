"""Typed active legitimacy records. These records are evidence/proposal objects; authority comes only from UGK admission."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from ugk.joint_admission.canonical import commitment
from .policy import CURRENT_ERA_ID, MIN_QUORUM_RANK_THETA

LEGITIMACY_RECORD_MODEL_ID = "legitimacy_record_model_v1"
LEGITIMACY_RECORD_TYPES = frozenset({"ASR_ASSESSMENT_EVIDENCE","THETA_DECLARATION","REFOUNDING_RECORD"})

@dataclass(frozen=True)
class ASRAssessmentEvidence:
    subject_commitment: str
    transition_class: str
    assessment_root: str
    fixed_context_root: str
    theta_root: str
    check_level: str
    result: str
    minimum_rank_theta: int
    court_version: str
    empirical_defeaters: tuple[str, ...]
    demonstrative_not_retroactively_required: bool = False
    standing_effect: str = "NONE"
    record_type: str = "ASR_ASSESSMENT_EVIDENCE"
    model_id: str = LEGITIMACY_RECORD_MODEL_ID
    @property
    def record_root(self): return commitment("UGK.LEGITIMACY.ASR_EVIDENCE_RECORD.v1", asdict(self))

@dataclass(frozen=True)
class ThetaDeclarationRecord:
    subject_commitment: str
    theta_root: str
    theta_epoch: str
    minimum_quorum_rank_theta: int = MIN_QUORUM_RANK_THETA
    standing_effect: str = "NONE"
    record_type: str = "THETA_DECLARATION"
    model_id: str = LEGITIMACY_RECORD_MODEL_ID
    @property
    def record_root(self): return commitment("UGK.LEGITIMACY.THETA_RECORD.v1", asdict(self))

@dataclass(frozen=True)
class RefoundingRecord:
    prior_era_id: str
    proposed_era_id: str
    prior_era_root: str
    proposed_era_root: str
    recognition_basis_root: str
    constitutional_remainder_root: str
    proposal_basis_roots: tuple[str, ...]
    ordinary_amendment_eligible: bool = False
    standing_effect: str = "NONE"
    record_type: str = "REFOUNDING_RECORD"
    model_id: str = LEGITIMACY_RECORD_MODEL_ID
    @property
    def record_root(self): return commitment("UGK.LEGITIMACY.REFOUNDING_RECORD.v1", asdict(self))


def surface_from_record(record) -> dict:
    body = asdict(record)
    rtype = body.get("record_type")
    if rtype not in LEGITIMACY_RECORD_TYPES:
        raise ValueError("LEGITIMACY_RECORD_TYPE_REFUSED")
    root = record.record_root
    return {
        "record_type": rtype,
        "record_root": root,
        "model_id": LEGITIMACY_RECORD_MODEL_ID,
        "fixed_context_root": body.get("fixed_context_root"),
        "theta_root": body.get("theta_root"),
        "check_level": body.get("check_level"),
        "result": body.get("result"),
        "era_id": body.get("prior_era_id") or CURRENT_ERA_ID,
        "record_body": body,
    }


def validate_surface_for_op(op: str, parameters: dict) -> dict:
    expected={
        "asr_assessment_evidence":"ASR_ASSESSMENT_EVIDENCE",
        "theta_declaration":"THETA_DECLARATION",
        "refounding_record":"REFOUNDING_RECORD",
    }.get(op)
    if expected is None:
        return {}
    s=parameters.get("legitimacy_record")
    if not isinstance(s,dict) or s.get("record_type")!=expected or not s.get("record_root"):
        raise ValueError("LEGITIMACY_RECORD_SURFACE_REFUSED")
    if s.get("model_id") != LEGITIMACY_RECORD_MODEL_ID:
        raise ValueError("LEGITIMACY_RECORD_MODEL_REFUSED")
    if expected=="ASR_ASSESSMENT_EVIDENCE" and (not s.get("fixed_context_root") or not s.get("theta_root") or not s.get("check_level")):
        raise ValueError("LEGITIMACY_RECORD_SURFACE_REFUSED")
    if expected=="THETA_DECLARATION" and not s.get("theta_root"):
        raise ValueError("LEGITIMACY_RECORD_SURFACE_REFUSED")
    return {
        "legitimacy_record_type": s.get("record_type"),
        "legitimacy_record_root": s.get("record_root"),
        "legitimacy_fixed_context_root": s.get("fixed_context_root"),
        "legitimacy_theta_root": s.get("theta_root"),
        "legitimacy_check_level": s.get("check_level"),
        "legitimacy_result": s.get("result"),
        "legitimacy_model_id": s.get("model_id"),
    }
