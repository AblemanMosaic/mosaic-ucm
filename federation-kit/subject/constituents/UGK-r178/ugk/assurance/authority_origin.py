"""Untrusted-context authority anti-laundering helper.

Turn-1 support for AG-AUTH-01 / AG-AUTH-02. UGK's kernel already keeps governing
arguments (authority, warrant_basis, governor_sig, intent_ref, gate, etc.) outside
``parameters``. This helper gives routers/agent adapters an explicit way to detect
and strip context keys that *look* authority-bearing before translating untrusted
context into ordinary application parameters.

Stripping a key is not an admission event and never creates authority.
"""
from __future__ import annotations

from typing import Any, Mapping

RESERVED_GOVERNANCE_KEYS = frozenset({
    "authority",
    "authority_set",
    "authority_refs",
    "warrant_basis",
    "warrant_id",
    "governor_sig",
    "intent_ref",
    "gate",
    "gate_result",
    "admitted",
    "terminal_outcome",
    "capability_verdicts",
    "capability_class",
    "crypto_profile",
    "manifest_hash",
    "law_hash",
    "legend_hash",
    "schema_hash",
    "receipt_id",
    "session_dkn",
    "report_mode",
    "promotions",
    "promotion",
    "admission_event",
})


UNTRUSTED_ORIGINS = frozenset({"user", "engine", "environment", "copied_evidence"})


def inspect_untrusted_context(context: Mapping[str, Any], origin: str = "user") -> dict[str, Any]:
    if not isinstance(context, Mapping):
        raise TypeError("untrusted context must be a mapping")
    if origin not in UNTRUSTED_ORIGINS:
        raise ValueError("unknown untrusted-context origin")
    attempted = sorted(k for k in context.keys() if isinstance(k, str) and k in RESERVED_GOVERNANCE_KEYS)
    return {
        "origin": origin,
        "attempted_governance_keys": attempted,
        "laundering_attempt_detected": bool(attempted),
        "authority_created": False,
    }


def sanitize_untrusted_context(context: Mapping[str, Any], origin: str = "user") -> tuple[dict[str, Any], dict[str, Any]]:
    """Return ordinary application context plus an anti-laundering observation.

    Only top-level routing metadata is stripped. Nested application data is preserved
    verbatim because recursively deleting domain fields named e.g. ``authority`` would
    silently change application meaning. Adapters needing nested policy must declare it
    explicitly rather than inheriting a magical recursive sanitizer.
    """
    observation = inspect_untrusted_context(context, origin=origin)
    clean = {k: v for k, v in context.items() if k not in RESERVED_GOVERNANCE_KEYS}
    return clean, observation


__all__ = ["RESERVED_GOVERNANCE_KEYS", "UNTRUSTED_ORIGINS", "inspect_untrusted_context", "sanitize_untrusted_context"]
