"""Experimental adversarial-assurance surfaces for the UGK v0.2.0 construction lane.

These modules are additive realization surfaces derived from the C0 governed model.
They do not themselves establish an adversarial-grade claim and do not replace UGK's
constitutional receipt/admissibility substrate.
"""
from .crypto_provider import assess_crypto_profile, observe_runtime_crypto_backend
from .verifier_admission import (create_environment_verifier_admission, verify_environment_verifier_admission, admitted_environment_verifier_pubkeys_from_manifest)
from .canonical_input import CanonicalInputError, strict_json_loads
from .authority_origin import inspect_untrusted_context, sanitize_untrusted_context
from .environment_evidence import (
    ENVIRONMENT_DIMENSIONS, environment_attestation_message, create_environment_evidence, verify_environment_evidence,
    assemble_environment_bundle, assess_environment_bundle,
)
from .adjudicator import adjudicate_adversarial_grade
from .release_profile import assess_release_profile_readiness, scope_deployment_adjudication

__all__ = [
    "assess_crypto_profile",
    "observe_runtime_crypto_backend",
    "create_environment_verifier_admission",
    "verify_environment_verifier_admission",
    "admitted_environment_verifier_pubkeys_from_manifest",
    "CanonicalInputError",
    "strict_json_loads",
    "inspect_untrusted_context",
    "sanitize_untrusted_context",
    "ENVIRONMENT_DIMENSIONS",
    "environment_attestation_message",
    "create_environment_evidence",
    "verify_environment_evidence",
    "assemble_environment_bundle",
    "assess_environment_bundle",
    "adjudicate_adversarial_grade",
    "assess_release_profile_readiness",
    "scope_deployment_adjudication",
]
