#!/usr/bin/env python3
"""Turn 5 court: hardened signer routing + governed environment-verifier admission."""
from __future__ import annotations

import ast
import json
import os
import tempfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def signing_routing_court() -> dict:
    failures: list[str] = []
    forbidden: list[str] = []
    # Production signers must route through ugk.crypto. Direct vendor use remains valid only in
    # conformance fixtures/vectors and the provider facade itself.
    allow = {
        "ugk/crypto.py",
        "ugk/assurance/environment_evidence.py",  # public-key verification primitive only; no sign import
    }
    for p in (ROOT / "ugk").rglob("*.py"):
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith("ugk/conformance/") or rel.startswith("ugk/vendor/") or rel in allow:
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=rel)
        except SyntaxError:
            forbidden.append(rel + ":syntax_unreadable")
            continue
        hit = False
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "ugk.vendor.ed25519":
                if any(alias.name in {"sign", "generate_keypair"} for alias in node.names):
                    hit = True
            elif isinstance(node, ast.Import):
                if any(alias.name == "ugk.vendor.ed25519" for alias in node.names):
                    hit = True
        if hit:
            forbidden.append(rel)
    if forbidden:
        failures.append("production_direct_reference_signer_imports:" + ",".join(sorted(forbidden)))
    expected = {
        "ugk/authority/authority_graph.py", "ugk/freshness.py", "ugk/governance/governor.py",
        "ugk/governance/policy.py", "ugk/csh.py", "ugk/cli.py",
    }
    routed = []
    for rel in sorted(expected):
        t = (ROOT / rel).read_text(encoding="utf-8")
        if "ugk.crypto" in t:
            routed.append(rel)
        else:
            failures.append("expected_crypto_facade_route_missing:" + rel)
    return {"pass": not failures, "failures": failures, "routed_surfaces": routed,
            "forbidden_direct_signer_imports": forbidden}


def hardened_provider_court() -> dict:
    failures: list[str] = []
    from ugk.crypto import (
        build_hardened_crypto_profile, generate_keypair, sign, verify,
        CryptoProviderUnavailable,
    )
    from ugk.assurance.crypto_provider import assess_crypto_profile
    from ugk.charter import DeploymentManifest, write_charter_artifacts
    from ugk.governance.governor import sign_as_governor, verify_governor
    import ugk.vendor.ed25519 as reference

    try:
        profile = build_hardened_crypto_profile(key_id="turn5-fixture")
    except Exception as exc:
        return {"pass": False, "failures": ["hardened_provider_unavailable:%s" % type(exc).__name__]}
    assessed = assess_crypto_profile(profile)
    if assessed.get("disposition") != "ESTABLISHED" or not assessed.get("adversarial_grade_eligible"):
        failures.append("hardened_profile_not_established")

    priv, pub = generate_keypair(profile)
    msg = b"UGK-TURN5-HARDENED-PROVIDER-ROUTING-v1"
    sig = sign(msg, priv, profile)
    if not verify(msg, sig, pub, profile):
        failures.append("hardened_self_verify_failed")
    if not reference.verify(msg, sig, pub):
        failures.append("hardened_signature_not_ed25519_interoperable")
    rsig = reference.sign(msg, priv)
    if not verify(msg, rsig, pub, profile):
        failures.append("reference_signature_not_hardened_verify_interoperable")

    # Exact provider binding is load-bearing: any fingerprint mutation refuses and must not fallback.
    tampered = dict(profile); tampered["provider_fingerprint"] = "00" * 32
    bad = assess_crypto_profile(tampered)
    if bad.get("disposition") != "REFUSED":
        failures.append("provider_fingerprint_substitution_not_refused")
    try:
        sign(msg, priv, tampered)
        failures.append("tampered_provider_binding_silently_signed")
    except CryptoProviderUnavailable:
        pass

    # Prove a production signing helper follows the ACTIVE deployment profile rather than the vendor
    # module.  Disable the reference sign function; the hardened route must still work.
    with tempfile.TemporaryDirectory(prefix="ugk-t5-hardened-") as td:
        manifest = DeploymentManifest.create(pub, phase_code="turn5-hardened-fixture",
                                             crypto_profile=profile, timestamp="2026-08-07T00:00:00Z")
        write_charter_artifacts(manifest, genesis_dir=td)
        old = os.environ.get("UGK_GENESIS_DIR")
        os.environ["UGK_GENESIS_DIR"] = td
        original_sign = reference.sign
        try:
            reference.sign = lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("reference signer must not be touched"))
            routed_sig = sign_as_governor(priv, msg)
            if not verify_governor(pub, msg, routed_sig):
                failures.append("active_hardened_governor_route_verify_failed")
        except Exception as exc:
            failures.append("active_hardened_route_failed:%s" % type(exc).__name__)
        finally:
            reference.sign = original_sign
            if old is None: os.environ.pop("UGK_GENESIS_DIR", None)
            else: os.environ["UGK_GENESIS_DIR"] = old

    return {
        "pass": not failures, "failures": failures, "profile": profile,
        "assessment": assessed,
        "provider_identity": {
            "backend": assessed.get("observed", {}).get("backend"),
            "provider_version": assessed.get("observed", {}).get("provider_version"),
            "provider_fingerprint": assessed.get("observed", {}).get("provider_fingerprint"),
            "openssl_version": assessed.get("observed", {}).get("openssl_version"),
        },
        "standing": "HARDENED_PROVIDER_ROUTING_ESTABLISHED_KEY_CUSTODY_SEPARATE",
    }


def verifier_admission_court() -> dict:
    failures: list[str] = []
    from ugk.vendor.ed25519 import generate_keypair, sign
    from ugk.assurance.verifier_admission import create_environment_verifier_admission
    from ugk.assurance.environment_evidence import (
        ENVIRONMENT_DIMENSIONS, environment_attestation_message, create_environment_evidence,
        assemble_environment_bundle, assess_environment_bundle,
    )
    from ugk.charter import DeploymentManifest, write_charter_artifacts

    governor_priv, governor_pub = generate_keypair()
    verifier_priv, verifier_pub = generate_keypair()
    other_priv, other_pub = generate_keypair()
    admission = create_environment_verifier_admission(verifier_id="turn5-independent-lab", verifier_pubkey=verifier_pub)
    manifest = DeploymentManifest.create(governor_pub, phase_code="turn5-admission-fixture",
        environment_verifier_admissions=[admission], timestamp="2026-08-07T00:00:00Z")
    if not manifest.verify_hash():
        failures.append("manifest_with_admission_hash_invalid")
    # Persistence is essential: the admission must survive charter write/load and remain in manifest_hash.
    with tempfile.TemporaryDirectory(prefix="ugk-t5-admission-") as td:
        write_charter_artifacts(manifest, genesis_dir=td)
        loaded = DeploymentManifest.load(td)
        if loaded is None or not loaded.verify_hash():
            failures.append("admission_manifest_roundtrip_invalid")
        elif tuple(loaded.environment_verifier_admissions or ()) != tuple(manifest.environment_verifier_admissions or ()):
            failures.append("admission_manifest_roundtrip_dropped_or_changed")

    subject = "ab" * 32; tool = "cd" * 32
    signed = []
    for dim in ENVIRONMENT_DIMENSIONS:
        obs = {"status": "fixture-independent-verified", "dimension": dim}
        msg = environment_attestation_message(dimension=dim, subject_commitment=subject,
            observer_id="turn5-independent-lab", observer_tool_sha256=tool,
            observations=obs, verifier_pubkey=verifier_pub)
        signed.append(create_environment_evidence(dimension=dim, subject_commitment=subject,
            observer_id="turn5-independent-lab", observer_tool_sha256=tool,
            grade="verified_external", observations=obs, verifier_pubkey=verifier_pub,
            verifier_signature=sign(msg, verifier_priv)))
    bundle = assemble_environment_bundle(signed, subject_commitment=subject)

    # Historical caller-supplied key path may show cryptographic matching but has zero final standing.
    caller = assess_environment_bundle(bundle, expected_subject_commitment=subject,
                                       trusted_verifier_pubkeys=[verifier_pub])
    if caller.get("disposition") != "ESTABLISHED" or caller.get("adversarial_grade_eligible"):
        failures.append("caller_supplied_key_gained_mint_standing_or_compat_broke")
    if caller.get("governed_verifier_admission"):
        failures.append("caller_supplied_key_misreported_as_governed_admission")

    governed = assess_environment_bundle(bundle, expected_subject_commitment=subject,
                                         deployment_manifest=manifest)
    if governed.get("disposition") != "ESTABLISHED" or not governed.get("adversarial_grade_eligible"):
        failures.append("manifest_governed_admission_did_not_establish_bundle")
    if not governed.get("governed_verifier_admission"):
        failures.append("manifest_admission_provenance_missing")

    no_admission = DeploymentManifest.create(governor_pub, phase_code="turn5-no-admission",
                                             timestamp="2026-08-07T00:00:00Z")
    absent = assess_environment_bundle(bundle, expected_subject_commitment=subject,
                                       deployment_manifest=no_admission)
    if absent.get("adversarial_grade_eligible") or absent.get("disposition") == "ESTABLISHED":
        failures.append("signed_verifier_without_manifest_admission_gained_standing")

    wrong_admission = create_environment_verifier_admission(verifier_id="wrong-lab", verifier_pubkey=other_pub)
    wrong_manifest = DeploymentManifest.create(governor_pub, phase_code="turn5-wrong-admission",
        environment_verifier_admissions=[wrong_admission], timestamp="2026-08-07T00:00:00Z")
    wrong = assess_environment_bundle(bundle, expected_subject_commitment=subject,
                                      deployment_manifest=wrong_manifest)
    if wrong.get("adversarial_grade_eligible") or wrong.get("disposition") == "ESTABLISHED":
        failures.append("wrong_manifest_admission_key_gained_standing")

    # Tampering a persisted admission without recomputing the manifest commitment must fail closed.
    tampered_manifest = manifest.to_dict()
    tampered_manifest["environment_verifier_admissions"][0]["verifier_id"] = "tampered"
    try:
        bad_manifest = DeploymentManifest(**tampered_manifest)
        bad = assess_environment_bundle(bundle, expected_subject_commitment=subject,
                                        deployment_manifest=bad_manifest)
        if bad.get("disposition") != "REFUSED" or bad.get("adversarial_grade_eligible"):
            failures.append("tampered_manifest_admission_not_refused")
    except Exception:
        pass

    return {
        "pass": not failures, "failures": failures,
        "admission_id": admission["admission_id"],
        "manifest_hash": manifest.manifest_hash,
        "caller_supplied_assessment": caller,
        "governed_manifest_assessment": governed,
        "absent_admission_assessment": absent,
        "wrong_admission_assessment": wrong,
        "standing": "MANIFEST_HASH_BOUND_GOVERNED_VERIFIER_ADMISSION_ESTABLISHED",
    }


def main() -> int:
    routing = signing_routing_court()
    hardened = hardened_provider_court()
    admission = verifier_admission_court()
    failures = []
    for name, result in (("routing", routing), ("hardened_provider", hardened), ("verifier_admission", admission)):
        if not result.get("pass"):
            failures.append(name + "_failed")
    out = {
        "schema": "ugk.adversarial-grade.turn5-crypto-verifier-admission-court.v1",
        "pass": not failures,
        "failures": failures,
        "signing_routing": routing,
        "hardened_provider": hardened,
        "verifier_admission": admission,
        "claim": "NOT_ESTABLISHED",
        "reason": "Turn 5 realizes hardened signer routing and governed verifier admission, but exact Turn-5 archive environment evidence and dual-interpreter recurrence are Turn-6 obligations.",
    }
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
