"""ugk/conformance/crypto_profile_gate.py — CRYPTO-S-01: charter crypto_profile binding.
GATE_GROUP = "integration"

Proves the law enacted by CRYPTO-S-01:
  1. a manifest WITHOUT crypto_profile verifies AND its manifest_hash is byte-identical to the
     pre-CRYPTO-S-01 body (the field is omitted when absent — backward-compat), and resolves to
     capability_class=reference (the 2B default);
  2. a manifest WITH a declared crypto_profile verifies, and its manifest_hash differs (the field
     is committed into manifest_hash, hence carried on session_open per CHARTER-S-02 / IEL-S-01);
  3. capability_class is a CLOSED set {reference,hardened,external} — a value outside it is refused
     (fail-closed), not silently accepted;
  4. the reference profile is correctly identified as the non-adversarial default;
  5. a present crypto_profile survives to_dict/write/load round-trip, so the committed field
     cannot disappear from the deployment artifact.

NOT_ESTABLISHED only if the charter API is absent.
"""
import hashlib
from ugk.conformance import NOT_ESTABLISHED


def run():
    try:
        from ugk.charter import DeploymentManifest, CAPABILITY_CLASSES, REFERENCE_CRYPTO_PROFILE
        from ugk.storage.binding import canonical_json as _cj
    except Exception as e:
        return NOT_ESTABLISHED, f"charter crypto_profile API not present: {e}"

    f = []
    pub = "ab" * 32
    ts = "2026-01-01T00:00:00Z"

    # (1) absent -> backward-compatible hash + reference default
    m0 = DeploymentManifest.create(pub, phase_code="ugk-substrate", timestamp=ts)
    # recompute the pre-CRYPTO-S-01 body (8 keys, no crypto_profile) and compare
    body8 = {"amendment_model": m0.amendment_model, "authority_model": m0.authority_model,
             "dimension_id": m0.dimension_id, "governor_pubkey": m0.governor_pubkey,
             "jurisdiction": m0.jurisdiction, "mosaic_root": m0.mosaic_root,
             "phase_code": m0.phase_code, "timestamp": m0.timestamp}
    if hashlib.sha256(_cj(body8)).hexdigest() != m0.manifest_hash:
        f.append("absent_profile_changed_manifest_hash(backward-compat broken)")
    if not m0.verify_hash():
        f.append("absent_profile_verify_hash_false")
    if m0.crypto_profile is not None:
        f.append("absent_profile_not_none")
    if m0.effective_crypto_profile().get("capability_class") != "reference":
        f.append("absent_profile_2B_default_not_reference")

    # (2) present -> verifies, distinct hash, committed
    prof = {"algorithm": "ed25519", "backend": "ugk.vendor.ed25519", "key_id": "k1", "capability_class": "reference"}
    m1 = DeploymentManifest.create(pub, phase_code="ugk-substrate", timestamp=ts, crypto_profile=prof)
    if not m1.verify_hash():
        f.append("present_profile_verify_hash_false")
    if m1.manifest_hash == m0.manifest_hash:
        f.append("present_profile_hash_not_distinct(field not committed)")
    if m1.effective_crypto_profile().get("capability_class") != "reference":
        f.append("present_profile_effective_wrong")
    # a hardened profile is also accepted and distinct
    m2 = DeploymentManifest.create(pub, phase_code="ugk-substrate", timestamp=ts,
                                   crypto_profile={"algorithm": "ed25519", "backend": "libsodium", "capability_class": "hardened"})
    if not m2.verify_hash() or m2.effective_crypto_profile().get("capability_class") != "hardened":
        f.append("hardened_profile_not_handled")

    # (3) closed set — fail-closed on a value outside {reference,hardened,external}
    rejected = False
    try:
        DeploymentManifest.create(pub, crypto_profile={"capability_class": "ultra"})
    except ValueError:
        rejected = True
    if not rejected:
        f.append("closed_set_not_enforced(bogus capability_class accepted)")
    if tuple(CAPABILITY_CLASSES) != ("reference", "hardened", "external"):
        f.append("capability_class_set_changed")

    # (4) reference profile identity
    if REFERENCE_CRYPTO_PROFILE.get("capability_class") != "reference" or "ed25519" not in REFERENCE_CRYPTO_PROFILE.get("algorithm", ""):
        f.append("reference_profile_misdeclared")

    # (5) persistence closure: the r173 field was committed in memory but to_dict()
    # omitted it, so write_charter_artifacts silently erased the declaration.
    import tempfile
    from pathlib import Path
    from ugk.charter import write_charter_artifacts
    with tempfile.TemporaryDirectory(prefix="ugk-crypto-profile-gate-") as td:
        write_charter_artifacts(m1, genesis_dir=td)
        persisted = Path(td, "DEPLOYMENT_MANIFEST.json").read_text(encoding="utf-8")
        if '"crypto_profile"' not in persisted:
            f.append("present_profile_not_persisted")
        loaded = DeploymentManifest.load(td)
        if loaded is None or loaded.crypto_profile != prof or not loaded.verify_hash():
            f.append("present_profile_roundtrip_failed")

    if f:
        return False, "CRYPTO-S-01 FAIL: " + ", ".join(f)
    return True, ("CRYPTO-S-01 PASS: absent->reference (2B, backward-compatible manifest_hash); "
                  "present->committed+distinct+persistent; closed-set {reference,hardened,external} fail-closed; reference profile = ugk.vendor.ed25519 (non-adversarial).")


if __name__ == "__main__":
    ok, detail = run()
    tag = "PASS" if ok is True else ("N/EST" if ok is NOT_ESTABLISHED else "FAIL")
    print(f"crypto_profile_gate: {tag}  {detail}")
