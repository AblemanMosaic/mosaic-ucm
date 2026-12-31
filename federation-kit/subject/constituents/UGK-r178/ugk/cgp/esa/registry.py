"""Historical compatibility import for ``ugk.cgp.esr.registry``.

The canonical registry is ESR (Evidence Specification Registry).  This module
exists only so historical imports do not break; it does not define a second
canonical registry.
"""
from ugk.cgp.esr.registry import REGISTRY, _validate_registry

__all__ = ["REGISTRY", "_validate_registry"]
