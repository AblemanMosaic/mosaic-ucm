"""Runtime crypto capability observation and declaration-vs-realization adjudication.

Turn 5 extends the Turn-1 truth boundary with an actually routable optional hardened
provider (``cryptography.ed25519``) behind ``ugk.crypto``.  Hardened provider identity
is deployment-bound by exact version + implementation fingerprint; unavailable or
mismatched providers fail closed and never fallback to the reference signer.

Key custody remains a separate environment-evidence obligation.  Therefore a hardened
provider can satisfy the *crypto* predicate without independently establishing the
aggregate adversarial-grade claim.
"""
from __future__ import annotations

from typing import Any, Mapping, Optional

from ugk.crypto import (
    ALGORITHM as REFERENCE_ALGORITHM,
    REFERENCE_BACKEND,
    HARDENED_BACKEND,
    observe_provider,
)

REFERENCE_BACKEND_SHA256_R173 = "2efaa593becac5408eb0a8b7cd6a60111f3de507c9c8f18fda85519b600b2c3b"
CAPABILITY_CLASSES = ("reference", "hardened", "external")


def observe_runtime_crypto_backend(profile: Optional[Mapping[str, Any]] = None) -> dict[str, Any]:
    """Observe the provider selected by the supplied/default profile without executing a signature."""
    obs = observe_provider(profile)
    # Preserve the Turn-1 reference-digest fields for compatibility and regression evidence.
    if obs.get("backend") == REFERENCE_BACKEND:
        obs = dict(obs)
        obs["expected_implementation_hash"] = REFERENCE_BACKEND_SHA256_R173
        if obs.get("implementation_hash") == REFERENCE_BACKEND_SHA256_R173 and obs.get("api_complete"):
            obs["integrity_state"] = "MATCH"
            obs["observed_capability_class"] = "reference"
        elif obs.get("implementation_hash"):
            obs["integrity_state"] = "SUBSTITUTED"
            obs["observed_capability_class"] = None
        else:
            obs["observed_capability_class"] = None
    elif obs.get("backend") == HARDENED_BACKEND:
        obs = dict(obs)
        obs["observed_capability_class"] = "hardened" if obs.get("integrity_state") == "MATCH" else None
    return obs


def _effective_declared_profile(profile: Optional[Mapping[str, Any]]) -> dict[str, Any]:
    if profile is None:
        return {
            "algorithm": REFERENCE_ALGORITHM,
            "backend": REFERENCE_BACKEND,
            "capability_class": "reference",
        }
    if not isinstance(profile, Mapping):
        raise ValueError("crypto profile must be a mapping or None")
    cp = dict(profile)
    cc = cp.get("capability_class")
    if cc not in CAPABILITY_CLASSES:
        raise ValueError("crypto profile capability_class is outside the closed set")
    if not isinstance(cp.get("algorithm"), str) or not cp.get("algorithm"):
        raise ValueError("crypto profile requires a non-empty algorithm")
    if not isinstance(cp.get("backend"), str) or not cp.get("backend"):
        raise ValueError("crypto profile requires a non-empty backend")
    if "key_id" in cp and cp["key_id"] is not None and not isinstance(cp["key_id"], str):
        raise ValueError("crypto profile key_id must be a string or null")
    return cp


def assess_crypto_profile(profile: Optional[Mapping[str, Any]]) -> dict[str, Any]:
    """Compare a committed/defaulted profile with its exact provider realization.

    ``reference`` is established but never adversarial-eligible.  ``hardened`` is
    crypto-eligible only when the exact deployment-bound provider version/fingerprint
    matches the active implementation.  ``external`` remains unrealized in Turn 5.
    """
    try:
        declared = _effective_declared_profile(profile)
    except ValueError as exc:
        return {
            "disposition": "REFUSED",
            "reason": "INVALID_DECLARED_CRYPTO_PROFILE",
            "detail": str(exc),
            "adversarial_grade_eligible": False,
        }

    if declared.get("algorithm", "").lower() != REFERENCE_ALGORITHM:
        return {
            "disposition": "REFUSED",
            "reason": "ALGORITHM_IDENTITY_MISMATCH",
            "declared": declared,
            "observed": observe_runtime_crypto_backend(declared),
            "adversarial_grade_eligible": False,
        }

    observed = observe_runtime_crypto_backend(declared)
    cc = declared.get("capability_class")
    backend = declared.get("backend")

    if cc == "reference":
        if backend != REFERENCE_BACKEND:
            return {"disposition": "REFUSED", "reason": "BACKEND_IDENTITY_MISMATCH",
                    "declared": declared, "observed": observed, "adversarial_grade_eligible": False}
        if observed.get("integrity_state") != "MATCH" or not observed.get("api_complete"):
            return {"disposition": "REFUSED", "reason": "RUNTIME_CRYPTO_BACKEND_INTEGRITY_NOT_ESTABLISHED",
                    "declared": declared, "observed": observed, "adversarial_grade_eligible": False}
        return {
            "disposition": "ESTABLISHED",
            "reason": "REFERENCE_DECLARATION_MATCHES_OBSERVED_REFERENCE_BACKEND",
            "declared": declared,
            "observed": observed,
            "adversarial_grade_eligible": False,
        }

    if cc == "hardened":
        if backend != HARDENED_BACKEND:
            return {"disposition": "REFUSED", "reason": "HARDENED_BACKEND_NOT_SUPPORTED",
                    "declared": declared, "observed": observed, "adversarial_grade_eligible": False}
        state = observed.get("integrity_state")
        if state == "MATCH" and observed.get("api_complete"):
            return {
                "disposition": "ESTABLISHED",
                "reason": "HARDENED_PROVIDER_EXACT_BINDING_ESTABLISHED",
                "declared": declared,
                "observed": observed,
                "adversarial_grade_eligible": True,
                "remaining_boundary": "KEY_CUSTODY_AND_HOST_CONFINEMENT_ARE_ENVIRONMENT_EVIDENCE_REQUIREMENTS",
            }
        if state in ("SUBSTITUTED", "UNSUPPORTED"):
            return {"disposition": "REFUSED", "reason": "HARDENED_PROVIDER_BINDING_MISMATCH",
                    "declared": declared, "observed": observed, "adversarial_grade_eligible": False}
        return {"disposition": "NOT_ESTABLISHED", "reason": "HARDENED_PROVIDER_BINDING_OR_RUNTIME_UNAVAILABLE",
                "declared": declared, "observed": observed, "adversarial_grade_eligible": False}

    # External protocol deliberately not invented in this turn: unsupported declarations refuse to
    # gain standing, and a future provider family can be added without weakening the hardened path.
    return {
        "disposition": "NOT_ESTABLISHED",
        "reason": "EXTERNAL_PROVIDER_PROTOCOL_NOT_REALIZED",
        "declared": declared,
        "observed": observed,
        "adversarial_grade_eligible": False,
    }


__all__ = [
    "CAPABILITY_CLASSES", "REFERENCE_ALGORITHM", "REFERENCE_BACKEND", "HARDENED_BACKEND",
    "REFERENCE_BACKEND_SHA256_R173", "observe_runtime_crypto_backend", "assess_crypto_profile",
]
