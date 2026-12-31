"""Content-addressed environment evidence for the adversarial-grade construction lane.

Turn-3 hardening of C0 AG-ENV-01 / AG-EVID-01 / AG-EVID-02.

Key rule: ``verified_external`` is NOT a self-asserted label.  A verified-external
record must carry a valid detached Ed25519 attestation.  Final assurance standing comes
only from a verifier admission committed into the deployment manifest (Turn 5
AG-AUTH-02); an assessment-time caller-supplied key set is retained solely for historical
fixture compatibility and has zero final-mint standing.

This prevents builder/user/engine context from laundering an ``external`` label or an
ad-hoc key parameter into standing.  The bundled Ed25519 implementation is used here
only as a signature-format verification primitive; this module does not upgrade UGK's
own signing capability.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable, Mapping

ENVIRONMENT_DIMENSIONS = (
    "process_isolation",
    "signer_key_custody",
    "filesystem_boundary",
    "runtime_identity",
    "network_boundary",
)
EVIDENCE_GRADES = ("observed", "verified_external")
SCHEMA = "ugk.environment-evidence.v2"
BUNDLE_SCHEMA = "ugk.environment-evidence-bundle.v2"
ATTESTATION_DOMAIN = b"UGK-ENVIRONMENT-EVIDENCE-ATTESTATION-v1\x00"


def _canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _hash(obj: Any) -> str:
    return hashlib.sha256(_canon(obj)).hexdigest()


def _record_body(*, dimension: str, subject_commitment: str, observer_id: str,
                 observer_tool_sha256: str, grade: str, observations: Mapping[str, Any],
                 evidence_refs: Iterable[str], verifier_pubkey: str | None = None) -> dict[str, Any]:
    body = {
        "schema": SCHEMA,
        "dimension": dimension,
        "subject_commitment": subject_commitment,
        "observer_id": observer_id,
        "observer_tool_sha256": observer_tool_sha256,
        "grade": grade,
        "observations": dict(observations),
        "evidence_refs": sorted(str(x) for x in evidence_refs),
    }
    if grade == "verified_external":
        body["verifier_pubkey"] = verifier_pubkey
    return body


def environment_attestation_message(*, dimension: str, subject_commitment: str,
                                    observer_id: str, observer_tool_sha256: str,
                                    observations: Mapping[str, Any],
                                    evidence_refs: Iterable[str] = (),
                                    verifier_pubkey: str) -> bytes:
    """Return the exact message an external verifier must sign.

    The verifier public key is included in the signed body to prevent key-substitution
    ambiguity.  ``grade`` is fixed to ``verified_external`` by construction.
    """
    body = _record_body(
        dimension=dimension, subject_commitment=subject_commitment,
        observer_id=observer_id, observer_tool_sha256=observer_tool_sha256,
        grade="verified_external", observations=observations, evidence_refs=evidence_refs,
        verifier_pubkey=verifier_pubkey,
    )
    return ATTESTATION_DOMAIN + _canon(body)


def create_environment_evidence(*, dimension: str, subject_commitment: str,
                                observer_id: str, observer_tool_sha256: str,
                                grade: str, observations: Mapping[str, Any],
                                evidence_refs: Iterable[str] = (),
                                verifier_pubkey: str | None = None,
                                verifier_signature: str | None = None) -> dict[str, Any]:
    if dimension not in ENVIRONMENT_DIMENSIONS:
        raise ValueError("unknown environment evidence dimension")
    if grade not in EVIDENCE_GRADES:
        raise ValueError("unknown environment evidence grade")
    for name, value in (("subject_commitment", subject_commitment),
                        ("observer_id", observer_id),
                        ("observer_tool_sha256", observer_tool_sha256)):
        if not isinstance(value, str) or not value:
            raise ValueError("%s must be a non-empty string" % name)
    body = _record_body(
        dimension=dimension, subject_commitment=subject_commitment,
        observer_id=observer_id, observer_tool_sha256=observer_tool_sha256,
        grade=grade, observations=observations, evidence_refs=evidence_refs,
        verifier_pubkey=verifier_pubkey,
    )
    if grade == "verified_external":
        if not isinstance(verifier_pubkey, str) or not verifier_pubkey:
            raise ValueError("verified_external requires verifier_pubkey")
        if not isinstance(verifier_signature, str) or not verifier_signature:
            raise ValueError("verified_external requires verifier_signature")
        from ugk.vendor.ed25519 import verify
        message = ATTESTATION_DOMAIN + _canon(body)
        if not verify(message, verifier_signature, verifier_pubkey):
            raise ValueError("verified_external signature invalid")
        body["verifier_signature"] = verifier_signature
    elif verifier_pubkey is not None or verifier_signature is not None:
        raise ValueError("observed evidence must not carry external verifier fields")
    body["evidence_hash"] = _hash(body)
    return body


def verify_environment_evidence(record: Mapping[str, Any], *,
                                expected_subject_commitment: str | None = None) -> tuple[bool, list[str]]:
    failures: list[str] = []
    d = dict(record)
    commitment = d.pop("evidence_hash", None)
    if d.get("schema") != SCHEMA:
        failures.append("schema_mismatch")
    if d.get("dimension") not in ENVIRONMENT_DIMENSIONS:
        failures.append("dimension_invalid")
    grade = d.get("grade")
    if grade not in EVIDENCE_GRADES:
        failures.append("grade_invalid")
    if not isinstance(d.get("observations"), dict):
        failures.append("observations_invalid")
    if commitment != _hash(d):
        failures.append("evidence_hash_mismatch")
    if expected_subject_commitment is not None and d.get("subject_commitment") != expected_subject_commitment:
        failures.append("stale_subject_commitment")
    if grade == "verified_external":
        pub = d.get("verifier_pubkey"); sig = d.get("verifier_signature")
        if not isinstance(pub, str) or not isinstance(sig, str):
            failures.append("external_attestation_missing")
        else:
            unsigned = dict(d); unsigned.pop("verifier_signature", None)
            from ugk.vendor.ed25519 import verify
            if not verify(ATTESTATION_DOMAIN + _canon(unsigned), sig, pub):
                failures.append("external_attestation_signature_invalid")
    else:
        if "verifier_pubkey" in d or "verifier_signature" in d:
            failures.append("observed_record_carries_external_attestation")
    return not failures, failures


def assemble_environment_bundle(records: Iterable[Mapping[str, Any]], *, subject_commitment: str) -> dict[str, Any]:
    normalized = [dict(r) for r in records]
    body = {
        "schema": BUNDLE_SCHEMA,
        "subject_commitment": subject_commitment,
        "records": sorted(normalized, key=lambda r: (r.get("dimension", ""), r.get("evidence_hash", ""))),
    }
    body["bundle_hash"] = _hash(body)
    return body


def assess_environment_bundle(bundle: Mapping[str, Any], *, expected_subject_commitment: str,
                              deployment_manifest: Any | None = None,
                              trusted_verifier_pubkeys: Iterable[str] = ()) -> dict[str, Any]:
    failures: list[str] = []
    caller_trusted = frozenset(str(x) for x in trusted_verifier_pubkeys)
    governed_admission = False
    admission_provenance: dict[str, Any] = {
        "governed_admission": False, "reason": "NO_GOVERNED_VERIFIER_ADMISSION", "failures": []
    }
    if deployment_manifest is not None:
        from ugk.assurance.verifier_admission import admitted_environment_verifier_pubkeys_from_manifest
        trusted, admission_provenance = admitted_environment_verifier_pubkeys_from_manifest(deployment_manifest)
        governed_admission = bool(admission_provenance.get("governed_admission"))
        if admission_provenance.get("failures"):
            failures.extend("admission:%s" % x for x in admission_provenance["failures"])
    else:
        # Backward-compatible fixture path only.  It can demonstrate signature/key matching,
        # but it never establishes final-mint authority because the key was supplied ad hoc.
        trusted = caller_trusted
        admission_provenance = {
            "governed_admission": False,
            "reason": "CALLER_SUPPLIED_TRUST_SET_ZERO_MINT_STANDING" if trusted else "NO_GOVERNED_VERIFIER_ADMISSION",
            "failures": [],
            "trusted_verifier_count": len(trusted),
        }
    d = dict(bundle)
    commitment = d.pop("bundle_hash", None)
    if d.get("schema") != BUNDLE_SCHEMA:
        failures.append("bundle_schema_mismatch")
    if d.get("subject_commitment") != expected_subject_commitment:
        failures.append("bundle_stale_subject_commitment")
    if commitment != _hash(d):
        failures.append("bundle_hash_mismatch")
    records = d.get("records")
    if not isinstance(records, list):
        failures.append("records_invalid")
        records = []

    by_dimension: dict[str, list[dict[str, Any]]] = {}
    for rec in records:
        ok, rf = verify_environment_evidence(rec, expected_subject_commitment=expected_subject_commitment)
        if not ok:
            failures.extend("record:%s" % x for x in rf)
        if isinstance(rec, dict):
            by_dimension.setdefault(str(rec.get("dimension")), []).append(rec)

    missing = [dim for dim in ENVIRONMENT_DIMENSIONS if dim not in by_dimension]
    signed_external = [dim for dim in ENVIRONMENT_DIMENSIONS
                       if any(r.get("grade") == "verified_external" for r in by_dimension.get(dim, []))]
    trusted_external = [dim for dim in ENVIRONMENT_DIMENSIONS
                        if any(r.get("grade") == "verified_external" and r.get("verifier_pubkey") in trusted
                               for r in by_dimension.get(dim, []))]
    if failures:
        disposition = "REFUSED"
        reason = "ENVIRONMENT_EVIDENCE_INVALID_OR_STALE"
    elif missing:
        disposition = "NOT_ESTABLISHED"
        reason = "ENVIRONMENT_EVIDENCE_DIMENSIONS_MISSING"
    elif len(trusted_external) != len(ENVIRONMENT_DIMENSIONS):
        disposition = "NOT_ESTABLISHED"
        reason = "TRUSTED_EXTERNAL_ENVIRONMENT_VERIFICATION_INCOMPLETE"
    else:
        disposition = "ESTABLISHED"
        reason = "ALL_ENVIRONMENT_DIMENSIONS_VERIFIED_BY_ADMITTED_EXTERNAL_VERIFIER"
    return {
        "disposition": disposition,
        "reason": reason,
        "failures": failures,
        "missing_dimensions": missing,
        "signed_external_dimensions": signed_external,
        "trusted_external_dimensions": trusted_external,
        # compat field retained, but trusted provenance is now reported explicitly below
        "externally_verified_dimensions": trusted_external,
        "trusted_verifier_count": len(trusted),
        "subject_commitment": expected_subject_commitment,
        "governed_verifier_admission": governed_admission,
        "verifier_admission_provenance": admission_provenance,
        "standing_effect": ("GOVERNED_DEPLOYMENT_ADMISSION" if governed_admission
                            else "CALLER_SUPPLIED_OR_ABSENT_ZERO_MINT_STANDING"),
        "adversarial_grade_eligible": disposition == "ESTABLISHED" and governed_admission,
    }


__all__ = [
    "ENVIRONMENT_DIMENSIONS", "EVIDENCE_GRADES", "SCHEMA", "BUNDLE_SCHEMA", "ATTESTATION_DOMAIN",
    "environment_attestation_message", "create_environment_evidence", "verify_environment_evidence",
    "assemble_environment_bundle", "assess_environment_bundle",
]
