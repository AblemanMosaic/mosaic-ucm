"""Deployment-manifest-bound admission of independent environment verifiers.

Turn 5 realization of C0 AG-AUTH-02.

A verifier public key gains environment-assurance standing only when a validated
``VerifierAdmission`` record is committed inside the DeploymentManifest and therefore
inside ``manifest_hash``.  Passing a key directly to an assessor is retained only as a
compatibility/test surface and has zero final-mint standing.

The admission record is content-addressed; the constitutional authority comes from the
founding deployment manifest that contains it, not from fields inside the record.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable, Mapping

SCHEMA = "ugk.environment-verifier-admission.v1"
PURPOSE = "environment_assurance"
SCOPE = "deployment"


def _canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _hash(obj: Any) -> str:
    return hashlib.sha256(_canon(obj)).hexdigest()


def create_environment_verifier_admission(*, verifier_id: str, verifier_pubkey: str,
                                          purpose: str = PURPOSE, scope: str = SCOPE,
                                          constraints: Mapping[str, Any] | None = None) -> dict[str, Any]:
    if not isinstance(verifier_id, str) or not verifier_id:
        raise ValueError("verifier_id must be non-empty")
    if not isinstance(verifier_pubkey, str) or len(verifier_pubkey) != 64:
        raise ValueError("verifier_pubkey must be 32-byte Ed25519 hex")
    try:
        bytes.fromhex(verifier_pubkey)
    except ValueError as exc:
        raise ValueError("verifier_pubkey must be valid hex") from exc
    if purpose != PURPOSE:
        raise ValueError("unsupported verifier admission purpose")
    if scope != SCOPE:
        raise ValueError("unsupported verifier admission scope")
    body = {
        "schema": SCHEMA,
        "verifier_id": verifier_id,
        "verifier_pubkey": verifier_pubkey.lower(),
        "purpose": purpose,
        "scope": scope,
        "constraints": dict(constraints or {}),
    }
    body["admission_id"] = _hash(body)
    return body


def verify_environment_verifier_admission(record: Mapping[str, Any]) -> tuple[bool, list[str]]:
    failures: list[str] = []
    d = dict(record)
    aid = d.pop("admission_id", None)
    if d.get("schema") != SCHEMA:
        failures.append("schema_mismatch")
    if not isinstance(d.get("verifier_id"), str) or not d.get("verifier_id"):
        failures.append("verifier_id_invalid")
    pub = d.get("verifier_pubkey")
    if not isinstance(pub, str) or len(pub) != 64:
        failures.append("verifier_pubkey_invalid")
    else:
        try: bytes.fromhex(pub)
        except ValueError: failures.append("verifier_pubkey_invalid")
    if d.get("purpose") != PURPOSE:
        failures.append("purpose_invalid")
    if d.get("scope") != SCOPE:
        failures.append("scope_invalid")
    if not isinstance(d.get("constraints"), dict):
        failures.append("constraints_invalid")
    if aid != _hash(d):
        failures.append("admission_id_mismatch")
    return not failures, failures


def normalize_environment_verifier_admissions(records: Iterable[Mapping[str, Any]] | None) -> tuple[dict[str, Any], ...] | None:
    if records is None:
        return None
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set(); seen_keys: set[str] = set()
    for rec in records:
        if not isinstance(rec, Mapping):
            raise ValueError("environment verifier admission must be a mapping")
        d = dict(rec)
        ok, failures = verify_environment_verifier_admission(d)
        if not ok:
            raise ValueError("invalid environment verifier admission: %s" % ",".join(failures))
        if d["admission_id"] in seen_ids:
            raise ValueError("duplicate environment verifier admission_id")
        if d["verifier_pubkey"] in seen_keys:
            raise ValueError("duplicate environment verifier pubkey")
        seen_ids.add(d["admission_id"]); seen_keys.add(d["verifier_pubkey"])
        out.append(d)
    out.sort(key=lambda x: (x["verifier_pubkey"], x["admission_id"]))
    return tuple(out)


def admitted_environment_verifier_pubkeys_from_manifest(manifest: Any) -> tuple[frozenset[str], dict[str, Any]]:
    """Derive trusted verifier keys only from a hash-valid DeploymentManifest.

    Returns ``(keys, provenance)``.  A malformed/unverified manifest yields no keys and
    an explicit refusal-grade provenance object rather than trusting partial contents.
    """
    if manifest is None or not callable(getattr(manifest, "verify_hash", None)):
        return frozenset(), {"governed_admission": False, "reason": "MANIFEST_MISSING_OR_INVALID_TYPE", "failures": ["manifest_invalid"]}
    if not manifest.verify_hash():
        return frozenset(), {"governed_admission": False, "reason": "MANIFEST_HASH_INVALID", "failures": ["manifest_hash_invalid"]}
    records = getattr(manifest, "environment_verifier_admissions", None)
    if not records:
        return frozenset(), {"governed_admission": True, "reason": "NO_ENVIRONMENT_VERIFIER_ADMISSIONS", "failures": [],
                             "manifest_hash": manifest.manifest_hash, "admission_ids": []}
    keys: set[str] = set(); ids: list[str] = []; failures: list[str] = []
    for rec in records:
        ok, rf = verify_environment_verifier_admission(rec)
        if not ok:
            failures.extend(rf)
            continue
        keys.add(rec["verifier_pubkey"]); ids.append(rec["admission_id"])
    if failures:
        return frozenset(), {"governed_admission": False, "reason": "ADMISSION_RECORD_INVALID", "failures": failures,
                             "manifest_hash": manifest.manifest_hash, "admission_ids": ids}
    return frozenset(keys), {"governed_admission": True, "reason": "DEPLOYMENT_MANIFEST_ADMISSION_ESTABLISHED", "failures": [],
                             "manifest_hash": manifest.manifest_hash, "admission_ids": sorted(ids), "trusted_verifier_count": len(keys)}


__all__ = [
    "SCHEMA", "PURPOSE", "SCOPE", "create_environment_verifier_admission",
    "verify_environment_verifier_admission", "normalize_environment_verifier_admissions",
    "admitted_environment_verifier_pubkeys_from_manifest",
]
