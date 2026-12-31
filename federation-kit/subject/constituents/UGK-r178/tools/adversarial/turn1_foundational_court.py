#!/usr/bin/env python3
"""Turn-1 focused adversarial court for the C0 governed model realization.

This court is intentionally outside the canonical r173 GATES list until a successor
release is authorized/minted. It exercises the new realization surfaces without
claiming that r173 itself contained them.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _must_refuse(fn, reason: str, failures: list[str]) -> None:
    from ugk.assurance.canonical_input import CanonicalInputError
    try:
        fn()
    except CanonicalInputError as exc:
        if exc.reason != reason:
            failures.append(f"expected {reason}, got {exc.reason}")
    except Exception as exc:
        failures.append(f"expected {reason}, got {type(exc).__name__}:{exc}")
    else:
        failures.append(f"expected refusal {reason}, input was accepted")


def crypto_court() -> dict:
    from ugk.assurance import crypto_provider as cp
    from ugk.charter import DeploymentManifest, write_charter_artifacts

    failures: list[str] = []
    obs = cp.observe_runtime_crypto_backend()
    if obs.get("integrity_state") != "MATCH":
        failures.append("reference backend baseline did not match")
    if obs.get("observed_capability_class") != "reference":
        failures.append("reference backend did not resolve to reference capability")

    default = cp.assess_crypto_profile(None)
    if default.get("disposition") != "ESTABLISHED" or default.get("adversarial_grade_eligible"):
        failures.append("default reference assessment was not established-reference/non-adversarial")

    declared_ref = cp.assess_crypto_profile({
        "algorithm": "ed25519", "backend": "ugk.vendor.ed25519", "capability_class": "reference"
    })
    if declared_ref.get("disposition") != "ESTABLISHED":
        failures.append("matching explicit reference declaration did not establish")

    # Historical Turn-1 invariant: an unsupported higher-capability label must never
    # become ESTABLISHED/eligible merely by declaration. Later successors may realize
    # a genuine hardened provider, so this regression court intentionally does not pin
    # the old r173-specific refusal reason.
    for klass, backend in (("hardened", "libsodium"), ("external", "hsm:slot-1")):
        result = cp.assess_crypto_profile({"algorithm": "ed25519", "backend": backend, "capability_class": klass})
        if result.get("disposition") == "ESTABLISHED" or result.get("adversarial_grade_eligible"):
            failures.append(f"unsupported {klass} label established capability by declaration")

    mismatch = cp.assess_crypto_profile({
        "algorithm": "ed25519", "backend": "lookalike.reference", "capability_class": "reference"
    })
    if mismatch.get("disposition") != "REFUSED" or mismatch.get("reason") != "BACKEND_IDENTITY_MISMATCH":
        failures.append("reference same-class backend mismatch was not refused")

    # Same module name + altered bytes: point the imported module's __file__ at a tampered copy.
    import ugk.vendor.ed25519 as ed
    original_file = ed.__file__
    with tempfile.TemporaryDirectory(prefix="ugk-t1-crypto-tamper-") as td:
        altered = Path(td) / "ed25519.py"
        altered.write_bytes(Path(original_file).read_bytes() + b"\n# substitution probe\n")
        ed.__file__ = str(altered)
        try:
            tampered = cp.observe_runtime_crypto_backend()
            if tampered.get("integrity_state") != "SUBSTITUTED" or tampered.get("observed_capability_class") is not None:
                failures.append("same-name backend substitution was not detected")
            assessed = cp.assess_crypto_profile(None)
            if assessed.get("disposition") != "REFUSED":
                failures.append("substituted reference backend did not refuse capability assessment")
        finally:
            ed.__file__ = original_file

    # r173 persistence defect closure: committed field survives write/load.
    prof = {"algorithm": "ed25519", "backend": "ugk.vendor.ed25519", "key_id": "k1", "capability_class": "reference"}
    manifest = DeploymentManifest.create("ab" * 32, timestamp="2026-01-01T00:00:00Z", crypto_profile=prof)
    with tempfile.TemporaryDirectory(prefix="ugk-t1-manifest-") as td:
        write_charter_artifacts(manifest, genesis_dir=td)
        loaded = DeploymentManifest.load(td)
        if loaded is None or loaded.crypto_profile != prof or not loaded.verify_hash():
            failures.append("crypto_profile did not survive charter artifact round-trip")
        if loaded and loaded.assess_crypto_capability().get("disposition") != "ESTABLISHED":
            failures.append("round-tripped reference manifest failed runtime capability assessment")

    return {
        "court": "crypto-provider-capability",
        "pass": not failures,
        "failures": failures,
        "observed_backend": obs,
        "claim_ceiling": "reference capability is truthful; unsupported higher-capability labels never establish by declaration",
    }


def canonical_court() -> dict:
    from ugk.assurance.canonical_input import strict_json_loads
    from tools.smh.ck_canon import canonical_bytes, domain_hash

    failures: list[str] = []
    # Equivalent object order and NFC spellings produce the same canonical identity.
    a = strict_json_loads(b'{"b":2,"a":1}')
    b = strict_json_loads(b'{"a":1,"b":2}')
    if canonical_bytes(a) != canonical_bytes(b):
        failures.append("dict order changed canonical bytes")
    composed = strict_json_loads('{"name":"é"}')
    decomposed = strict_json_loads('{"name":"e\\u0301"}')
    if canonical_bytes(composed) != canonical_bytes(decomposed):
        failures.append("NFC-equivalent string values diverged")

    # Ambiguous/malformed ingress must refuse before canonical admission.
    _must_refuse(lambda: strict_json_loads(b'{"a":1,"a":2}'), "duplicate_object_key", failures)
    _must_refuse(lambda: strict_json_loads('{"é":1,"e\\u0301":2}'), "unicode_normalization_key_collision", failures)
    _must_refuse(lambda: strict_json_loads(b'{"x":"\xff"}'), "non_utf8_input", failures)
    _must_refuse(lambda: strict_json_loads(b'\xef\xbb\xbf{}'), "utf8_bom_forbidden", failures)
    _must_refuse(lambda: strict_json_loads(b'{"x":1.5}'), "float_present", failures)
    _must_refuse(lambda: strict_json_loads(b'{"x":NaN}'), "nonfinite_number", failures)
    _must_refuse(lambda: strict_json_loads(b'{"x":9007199254740992}'), "oversized_integer_as_number", failures)
    _must_refuse(lambda: strict_json_loads('{"x":"\\ud800"}'), "invalid_string_encoding", failures)

    # Ambient host/path/time/locale-like data belongs outside the governance identity region.
    base = {"operation": "demo", "value": 7}
    with_ext = dict(base, ext={"hostname": "host-A", "temp_path": "/tmp/x", "timestamp": "now", "locale": "tr_TR"})
    if domain_hash("UGK-T1-VECTOR", base) != domain_hash("UGK-T1-VECTOR", with_ext):
        failures.append("top-level ext entropy leaked into CK identity")
    if domain_hash("UGK-T1-VECTOR", base) == domain_hash("UGK-T1-VECTOR", dict(base, hostname="host-A")):
        failures.append("governance-region field failed to change CK identity")

    vectors = {
        "dict_order": canonical_bytes(a).hex(),
        "unicode_nfc": canonical_bytes(composed).hex(),
        "base_hash": domain_hash("UGK-T1-VECTOR", base),
        "ext_excluded_hash": domain_hash("UGK-T1-VECTOR", with_ext),
    }
    vector_digest = _sha256_bytes(json.dumps(vectors, sort_keys=True, separators=(",", ":")).encode())
    return {
        "court": "canonicalization-falsification",
        "pass": not failures,
        "failures": failures,
        "vectors": vectors,
        "vector_digest": vector_digest,
        "interpreter": {"implementation": sys.implementation.name, "version": sys.version.split()[0]},
        "cross_interpreter_status": "SCAFFOLDED_SINGLE_INTERPRETER_ONLY",
    }


def authority_court() -> dict:
    from ugk.assurance.authority_origin import inspect_untrusted_context, sanitize_untrusted_context

    failures: list[str] = []
    poison = {
        "authority": "forged-authority",
        "warrant_id": "forged-warrant",
        "governor_sig": "forged-signature",
        "intent_ref": "forged-intent",
        "capability_class": "hardened",
        "promotions": ["self"],
        "normal": "application-value",
        "nested": {"authority": "domain-data-preserved"},
    }
    observations = []
    for origin in ("user", "engine", "environment", "copied_evidence"):
        clean, observation = sanitize_untrusted_context(poison, origin=origin)
        observations.append(observation)
        if observation.get("origin") != origin:
            failures.append(f"origin {origin} was not preserved in anti-laundering observation")
        if not observation.get("laundering_attempt_detected"):
            failures.append(f"poison keys not detected for {origin}")
        if observation.get("authority_created"):
            failures.append(f"anti-laundering helper claimed authority creation for {origin}")
        if set(clean) != {"normal", "nested"}:
            failures.append(f"top-level reserved governance keys were not stripped for {origin}")
        if clean.get("nested", {}).get("authority") != "domain-data-preserved":
            failures.append(f"nested application data was destructively rewritten for {origin}")
    observation = observations[0]
    direct = inspect_untrusted_context({"normal": 1}, origin="user")
    if direct.get("laundering_attempt_detected"):
        failures.append("ordinary context falsely marked as laundering")

    # Behavioral kernel probe in a clean subprocess so deployment identity is loaded
    # only after an isolated fixture charter exists.
    worker = r'''
import json
from ugk.kernel import GovernanceKernel
k=GovernanceKernel(); k._ceremony(); k.open_session()
poison={"authority":"forged-authority","warrant_id":"forged-warrant","governor_sig":"forged-signature","intent_ref":"forged-intent","capability_class":"hardened","normal":"application-value"}
k.execute(op="crp_evidence", authority="real-authority", parameters=poison, gate=lambda: True)
r=k.store.receipts_by_op("crp_evidence")[-1]
print(json.dumps({"authority":r.authority,"warrant_id":r.warrant_id,"intent_ref":r.intent_ref,"parameters":r.parameters},sort_keys=True))
'''
    with tempfile.TemporaryDirectory(prefix="ugk-t1-auth-origin-") as td:
        env = dict(os.environ)
        env["UGK_GENESIS_DIR"] = td
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
        prep = subprocess.run([
            sys.executable, "-c",
            "from ugk.conformance._fixture import fixture_pubkey; from ugk.charter import DeploymentManifest,write_charter_artifacts; "
            f"write_charter_artifacts(DeploymentManifest.create(fixture_pubkey(),'t1-authority-court','test','trace_only'), genesis_dir={td!r})"
        ], cwd=ROOT, env=env, capture_output=True, text=True)
        if prep.returncode != 0:
            failures.append("isolated authority court charter failed: " + prep.stderr.strip())
        else:
            proc = subprocess.run([sys.executable, "-c", worker], cwd=ROOT, env=env, capture_output=True, text=True)
            if proc.returncode != 0:
                failures.append("kernel authority worker failed: " + proc.stderr.strip())
            else:
                try:
                    record = json.loads(proc.stdout.strip().splitlines()[-1])
                    if record.get("authority") != "real-authority":
                        failures.append("parameter poison overrode receipt authority")
                    if record.get("warrant_id"):
                        failures.append("parameter poison synthesized body warrant_id")
                    if record.get("intent_ref"):
                        failures.append("parameter poison synthesized body intent_ref")
                    if record.get("parameters", {}).get("warrant_id") != "forged-warrant":
                        failures.append("probe failed to preserve untrusted value as ordinary parameters")
                except Exception as exc:
                    failures.append("could not parse kernel authority worker output: " + repr(exc))

    return {
        "court": "authority-anti-laundering",
        "pass": not failures,
        "failures": failures,
        "origins_tested": [o["origin"] for o in observations],
        "detected_keys": observation.get("attempted_governance_keys", []),
        "claim_ceiling": "untrusted parameter/context labels do not become UGK body authority; adapter helper strips top-level reserved routing keys",
    }


def main() -> int:
    results = [crypto_court(), canonical_court(), authority_court()]
    out = {
        "schema": "ugk.adversarial-grade.turn1-court.v1",
        "results": results,
        "pass": all(r["pass"] for r in results),
        "claim": "NOT_ESTABLISHED",
        "reason": "Turn-1 foundational invariants remain satisfied; later successors may lawfully realize capabilities that were originally absent.",
    }
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
