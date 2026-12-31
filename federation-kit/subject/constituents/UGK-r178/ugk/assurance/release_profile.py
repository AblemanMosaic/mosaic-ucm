"""Adversarial-profile claim separation for UGK v0.2.0.

A reusable release and a concrete deployment are different subjects.

* ``release_profile_readiness`` asks whether the UGK release correctly realizes the
  adversarial-grade *profile contract*: truthful crypto capability binding, explicit
  deployment-environment evidence, governed verifier admission, bypass courts,
  release synchronization, independent verification and stale-evidence refusal.
* ``deployment_adversarial_grade`` remains a deployment-scoped claim over actual
  environment evidence and actual provider/runtime state.

The generic release MUST NOT inherit process/network/key-custody standing from the
builder host.  Conversely, the absence of one deployment's environment evidence does
not refute the release's ability to require and adjudicate such evidence fail-closed.
"""
from __future__ import annotations
from typing import Any, Mapping

RELEASE_PROFILE_SCHEMA = "ugk.adversarial-grade.release-profile-readiness.v1"
DEPLOYMENT_SCOPE_SCHEMA = "ugk.adversarial-grade.deployment-standing.v1"

_RELEASE_REQUIREMENTS = (
    "crypto_capability_contract",
    "environment_evidence_contract",
    "governed_verifier_admission_contract",
    "authority_anti_laundering",
    "canonicalization_falsification",
    "execution_bypass_court",
    "release_sync_enforced",
    "independent_verifier_boundary",
    "exact_evidence_staleness",
)


def assess_release_profile_readiness(evidence: Mapping[str, Any]) -> dict[str, Any]:
    """Adjudicate generic release/profile support, never deployment standing.

    ``evidence`` is expected to be assembled by an independent release court from
    concrete verifier outputs.  This pure function does not grant authority to the
    supplied booleans; it only provides a closed vocabulary and prevents subject
    conflation in downstream release tooling.
    """
    e = dict(evidence)
    requirements = {name: bool(e.get(name)) for name in _RELEASE_REQUIREMENTS}
    failures = sorted(name for name, ok in requirements.items() if not ok)
    disposition = "ESTABLISHED" if not failures else "NOT_ESTABLISHED"
    return {
        "schema": RELEASE_PROFILE_SCHEMA,
        "subject_kind": "GENERIC_UGK_RELEASE_PROFILE",
        "disposition": disposition,
        "reason": ("ALL_RELEASE_PROFILE_REQUIREMENTS_ESTABLISHED" if not failures
                   else "ONE_OR_MORE_RELEASE_PROFILE_REQUIREMENTS_NOT_ESTABLISHED"),
        "requirements": requirements,
        "missing_requirements": failures,
        "profile_ready": not failures,
        "deployment_adversarial_grade_eligible": False,
        "standing_effect": "GENERIC_PROFILE_SUPPORT_ONLY",
        "environment_standing_rule": "DEPLOYMENT_SPECIFIC_EXTERNAL_EVIDENCE_REQUIRED_PER_DEPLOYMENT",
    }


def scope_deployment_adjudication(adjudication: Mapping[str, Any], *,
                                  deployment_subject_commitment: str | None = None) -> dict[str, Any]:
    """Wrap the existing assurance adjudication as an explicitly deployment-scoped claim."""
    a = dict(adjudication)
    established = a.get("disposition") == "ESTABLISHED" and bool(a.get("adversarial_grade_eligible"))
    return {
        "schema": DEPLOYMENT_SCOPE_SCHEMA,
        "subject_kind": "CONCRETE_DEPLOYMENT",
        "subject_commitment": deployment_subject_commitment,
        "disposition": "ESTABLISHED" if established else a.get("disposition", "NOT_ESTABLISHED"),
        "adversarial_grade_eligible": established,
        "source_adjudication": a,
        "standing_effect": "DEPLOYMENT_SCOPED_ASSURANCE_ONLY",
        "release_globalization_forbidden": True,
    }


__all__ = [
    "RELEASE_PROFILE_SCHEMA", "DEPLOYMENT_SCOPE_SCHEMA",
    "assess_release_profile_readiness", "scope_deployment_adjudication",
]
