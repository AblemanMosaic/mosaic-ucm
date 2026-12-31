"""Evidence-derived assurance adjudication for the v0.2.0 construction lane.

This is deliberately conservative: it can refuse contradictory/stale evidence and can
preserve NOT_ESTABLISHED, but it cannot manufacture adversarial standing from labels.
"""
from __future__ import annotations
from typing import Any, Mapping

SCHEMA = "ugk.adversarial-assurance-adjudication.v1"


def adjudicate_adversarial_grade(*, crypto: Mapping[str, Any], environment: Mapping[str, Any],
                                 execution: Mapping[str, Any], synchronization: Mapping[str, Any],
                                 cross_interpreter: Mapping[str, Any] | None = None) -> dict[str, Any]:
    inputs = {
        "crypto": dict(crypto),
        "environment": dict(environment),
        "execution": dict(execution),
        "synchronization": dict(synchronization),
        "cross_interpreter": dict(cross_interpreter or {}),
    }
    refusals = []
    if inputs["crypto"].get("disposition") == "REFUSED":
        refusals.append("crypto")
    if inputs["environment"].get("disposition") == "REFUSED":
        refusals.append("environment")
    if inputs["execution"].get("disposition") == "REFUSED" or inputs["execution"].get("pass") is False:
        refusals.append("execution")
    if inputs["synchronization"].get("disposition") == "REFUSED" or inputs["synchronization"].get("pass") is False:
        refusals.append("synchronization")
    if inputs["cross_interpreter"].get("disposition") == "REFUSED":
        refusals.append("cross_interpreter")

    requirements = {
        "crypto_adversarial_eligible": bool(inputs["crypto"].get("adversarial_grade_eligible")),
        "environment_adversarial_eligible": bool(inputs["environment"].get("adversarial_grade_eligible")),
        "execution_bypass_court_pass": bool(inputs["execution"].get("pass")),
        "release_sync_enforced": bool(inputs["synchronization"].get("release_enforced") and inputs["synchronization"].get("pass")),
        "cross_interpreter_recurrence": bool(inputs["cross_interpreter"].get("established")),
    }

    if refusals:
        disposition = "REFUSED"
        reason = "CONTRADICTORY_OR_INVALID_ASSURANCE_EVIDENCE"
    elif all(requirements.values()):
        disposition = "ESTABLISHED"
        reason = "ALL_ADVERSARIAL_GRADE_REQUIREMENTS_ESTABLISHED"
    else:
        disposition = "NOT_ESTABLISHED"
        reason = "ONE_OR_MORE_ADVERSARIAL_GRADE_REQUIREMENTS_NOT_ESTABLISHED"
    return {
        "schema": SCHEMA,
        "disposition": disposition,
        "reason": reason,
        "refused_inputs": refusals,
        "requirements": requirements,
        "adversarial_grade_eligible": disposition == "ESTABLISHED",
    }


__all__ = ["SCHEMA", "adjudicate_adversarial_grade"]
