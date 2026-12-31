"""Historical compatibility surface for the former CGP Evidence Specification Architecture.

Canonical vocabulary from Turn 3 onward:

    ESR = Evidence Specification Registry      -> ``ugk.cgp.esr``
    ESA = Epistemic Situational Awareness      -> ``ugk.core.esa`` / SRSA ESA axis

This module is a resolver-only compatibility alias.  Historical ``CGP-ESA-*``
identifiers are accepted and resolve to canonical ``CGP-ESR-*`` identifiers;
new evidence MUST emit ESR identifiers.  No second registry is maintained here.
"""
from ugk.cgp.esr import (
    REGISTRY,
    registry_cap_ids,
    legacy_map,
    historical_esa_alias_map,
    canonicalize_cap_id,
    get_cap,
    cap_class,
    by_class,
)

__all__ = [
    "REGISTRY", "registry_cap_ids", "legacy_map", "historical_esa_alias_map",
    "canonicalize_cap_id", "get_cap", "cap_class", "by_class",
]
