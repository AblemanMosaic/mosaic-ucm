"""Active LEG-S legitimacy policy for the Amendment-30 successor frame."""
from __future__ import annotations

MIN_QUORUM_RANK_THETA = 2  # LEG-S-02 constitutional parameter k

ASR_SCOPE = {
    "CONSTITUTIONAL_AMENDMENT_ADMISSION": "EXACT_REQUIRED",
    "RELEASE_MINT_ADMISSION": "EXACT_REQUIRED",
    "VERIFIER_ADMISSION": "EXACT_REQUIRED",
    "ENVIRONMENT_VERIFIER_ADMISSION": "EXACT_REQUIRED",
    "PROMOTION_TO_ESTABLISHED": "EXACT_REQUIRED",
    "ROUTINE_JOINT_ADMISSION": "BOUNDED_PERMITTED",
    "LOW_CEILING_SELF_REPORT": "OUT_OF_ASR_PROTECTED_SCOPE",
    "PURE_OBSERVATION": "OUT_OF_ASR_PROTECTED_SCOPE",
}

PERMANENT_UNAVAILABILITY_CODES = frozenset({
    "SUBJECT_TERMINATED",
    "JURISDICTION_RETIRED_BY_GOVERNED_ACT",
})

ACTIVATION_EMPIRICAL_DEFEATERS = (
    "COURT_VERSION_CHANGED",
    "THETA_SCHEMA_CHANGED",
    "CORPUS_ROOT_CHANGED",
    "GROUND_TRUTH_REVISED",
)

CURRENT_ERA_ID = "UGK-ERA-1"


def asr_requirement_for(transition_class: str) -> str:
    try:
        return ASR_SCOPE[transition_class]
    except KeyError as exc:
        raise ValueError(f"LEGITIMACY_SCOPE_UNENUMERATED_REFUSED:{transition_class}") from exc


def validate_permanent_unavailability(code: str | None) -> str | None:
    if code is None:
        return None
    if code not in PERMANENT_UNAVAILABILITY_CODES:
        raise ValueError(f"GOVERNANCE_LIVENESS_EXEMPTION_UNREGISTERED_REFUSED:{code}")
    return code
