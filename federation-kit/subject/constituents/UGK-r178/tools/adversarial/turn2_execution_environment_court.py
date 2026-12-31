#!/usr/bin/env python3
"""Turn-2 execution/effect/environment court for the C0 adversarial-grade model."""
from __future__ import annotations

import hashlib
import importlib
import contextlib
import io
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

FOCUSED_GATES = (
    "choke_point_gate",
    "effect_atomicity_declaration_gate",
    "external_irreversible_pilot_gate",
    "external_reversible_gate",
    "defer_lifecycle_gate",
    "migration_gate",
    "effect_trail_integrity_gate",
)
SUBJECT_SURFACES = (
    "ugk/kernel.py",
    "ugk/transport/broker.py",
    "ugk/transport/rpc.py",
    "ugk/transport/agent.py",
    "ugk/migration/abletools.py",
    "ugk/assurance/crypto_provider.py",
    "ugk/assurance/environment_evidence.py",
    "ugk/assurance/adjudicator.py",
    "tools/adversarial/effect_path_inventory.py",
    "tools/adversarial/model_realization_sync.py",
    "tools/adversarial/release_sync_gate.py",
    "tools/release/certify_release.py",
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def subject_commitment() -> str:
    rows = []
    for rel in SUBJECT_SURFACES:
        p = ROOT / rel
        rows.append([rel, sha(p)])
    return hashlib.sha256(json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def focused_execution_court() -> dict:
    from tools.adversarial.effect_path_inventory import inventory
    failures = []
    inv = inventory()
    if not inv.get("pass"):
        failures.extend("inventory:" + x for x in inv.get("failures", []))
    gate_results = []
    # Some adapter/lifecycle gates deliberately require a founded deployment.  Found once in an
    # isolated temp genesis so the focused court exercises the real ACTIVE path without touching
    # the repository or weakening fail-closed boot semantics.
    saved_genesis = os.environ.get("UGK_GENESIS_DIR")
    with tempfile.TemporaryDirectory(prefix="ugk-t2-focused-genesis-") as td:
        os.environ["UGK_GENESIS_DIR"] = td
        from ugk.conformance._fixture import fixture_pubkey
        from ugk.charter import DeploymentManifest, write_charter_artifacts
        write_charter_artifacts(DeploymentManifest.create(
            fixture_pubkey(), "turn2-execution-court", "test", "trace_only"), genesis_dir=td)
        for name in FOCUSED_GATES:
            captured_out = io.StringIO(); captured_err = io.StringIO()
            try:
                mod = importlib.import_module("ugk.conformance." + name)
                with contextlib.redirect_stdout(captured_out), contextlib.redirect_stderr(captured_err):
                    ok, detail = mod.run()
            except Exception as exc:
                ok, detail = False, "%s:%s" % (type(exc).__name__, exc)
            gate_results.append({
                "gate": name, "pass": bool(ok), "detail": detail,
                "captured_stdout": captured_out.getvalue(),
                "captured_stderr": captured_err.getvalue(),
            })
            if not ok:
                failures.append("gate_failed:" + name)
    if saved_genesis is None:
        os.environ.pop("UGK_GENESIS_DIR", None)
    else:
        os.environ["UGK_GENESIS_DIR"] = saved_genesis
    categories = {
        "normal": "choke_point_gate + effect_atomicity_declaration_gate",
        "exception": "PURE/STORE_LOCAL structural abort + external honest in-doubt paths in focused gates",
        "retry": "external irreversible/reversible gates prove store-terminal retry never re-invokes effect",
        "recovery": "external reconciliation paths write terminals without invoking external effects",
        "reconciliation": "external reversible/irreversible gates prove explicit evidence-ref reconciliation",
        "lifecycle_helper": "defer_lifecycle_gate proves resume_continuation re-enters execute",
        "maintenance": "static runtime inventory found no distinct effect-capable maintenance executor",
        "async_adapter": "RPC threading surface routes to execute; static inventory found no direct threaded effect executor",
        "adapter": "choke_point_gate + migration_gate prove CLI/RPC/Agent/AbleTools routing",
        "compensation": "external_reversible_gate proves receipt-before-compensation-effect and no auto-compensation",
    }
    return {
        "pass": not failures,
        "disposition": "ESTABLISHED" if not failures else "REFUSED",
        "failures": failures,
        "inventory_commitment": inv.get("inventory_commitment"),
        "direct_effect_calls_outside_kernel": inv.get("direct_effect_calls_outside_kernel"),
        "focused_gates": gate_results,
        "categories": categories,
        "classified_remainders": [
            "effect() callable internals remain opaque unless they re-enter kernel.execute()",
            "CPython/runtime/OS internals are not made receipted by this court",
            "static Python routing closure is not a proof about native code outside the declared surface",
        ],
    }


def environment_court(commitment: str) -> dict:
    from ugk.assurance.environment_evidence import (
        ENVIRONMENT_DIMENSIONS, create_environment_evidence, assemble_environment_bundle,
        assess_environment_bundle, verify_environment_evidence,
    )
    observer_hash = sha(ROOT / "tools/adversarial/turn2_execution_environment_court.py")
    records = []
    for dim in ENVIRONMENT_DIMENSIONS:
        records.append(create_environment_evidence(
            dimension=dim,
            subject_commitment=commitment,
            observer_id="turn2-local-self-observation",
            observer_tool_sha256=observer_hash,
            grade="observed",
            observations={"status": "observed_only", "claim": "not externally verified"},
            evidence_refs=["construction/adversarial_grade/T2/T2-IMPLEMENTATION-REPORT.md"],
        ))
    bundle = assemble_environment_bundle(records, subject_commitment=commitment)
    assessment = assess_environment_bundle(bundle, expected_subject_commitment=commitment)
    failures = []
    if assessment.get("disposition") != "NOT_ESTABLISHED":
        failures.append("self-observation incorrectly established external environment assurance")
    stale = dict(records[0]); stale["subject_commitment"] = "00" * 32
    ok, stale_failures = verify_environment_evidence(stale, expected_subject_commitment=commitment)
    if ok or "stale_subject_commitment" not in stale_failures:
        failures.append("stale environment evidence was not refused")
    tampered = dict(records[1]); tampered["observations"] = {"status": "forged"}
    ok2, tamper_failures = verify_environment_evidence(tampered, expected_subject_commitment=commitment)
    if ok2 or "evidence_hash_mismatch" not in tamper_failures:
        failures.append("tampered environment evidence was not refused")
    return {
        "pass": not failures,
        "failures": failures,
        "subject_commitment": commitment,
        "record_hashes": {r["dimension"]: r["evidence_hash"] for r in records},
        "bundle_hash": bundle["bundle_hash"],
        "assessment": assessment,
        "stale_probe_failures": stale_failures,
        "tamper_probe_failures": tamper_failures,
        "bundle": bundle,
    }


def sync_negative_court() -> dict:
    """Prove the same gate used by release certification fails on protected drift."""
    gate = ROOT / "tools/adversarial/release_sync_gate.py"
    registry = ROOT / "construction/adversarial_grade/T2/PROTECTED-SURFACE-REGISTRY.json"
    if not registry.exists():
        return {"pass": False, "failures": ["turn2 registry missing"]}
    failures = []
    clean = subprocess.run([sys.executable, str(gate), "--root", str(ROOT)], cwd=ROOT,
                           capture_output=True, text=True)
    if clean.returncode != 0:
        failures.append("clean release sync did not pass")
    with tempfile.TemporaryDirectory(prefix="ugk-t2-sync-drift-") as td:
        dst = Path(td) / "tree"
        # Copy only after registry is sealed; this is a negative probe of exact current bytes.
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "genesis"))
        target = dst / "ugk/assurance/environment_evidence.py"
        target.write_bytes(target.read_bytes() + b"\n# synthetic protected drift probe\n")
        drift = subprocess.run([sys.executable, str(dst / "tools/adversarial/release_sync_gate.py"),
                                "--root", str(dst)], cwd=dst, capture_output=True, text=True)
        if drift.returncode == 0:
            failures.append("protected drift did not fail release sync")
        try:
            out = json.loads(drift.stdout)
            if not any("surface_hash_mismatch:ugk/assurance/environment_evidence.py" == x
                       for x in out.get("failures", [])):
                failures.append("protected drift failure was not attributable to exact surface")
        except Exception:
            failures.append("could not parse protected drift gate output")
    return {"pass": not failures, "failures": failures, "release_enforced": True}


def main() -> int:
    commit = subject_commitment()
    execution = focused_execution_court()
    environment = environment_court(commit)
    sync = sync_negative_court()
    from ugk.assurance.crypto_provider import assess_crypto_profile
    from ugk.assurance.adjudicator import adjudicate_adversarial_grade
    crypto = assess_crypto_profile(None)
    adjudication = adjudicate_adversarial_grade(
        crypto=crypto,
        environment=environment["assessment"],
        execution=execution,
        synchronization={"pass": sync["pass"], "release_enforced": True,
                         "disposition": "ESTABLISHED" if sync["pass"] else "REFUSED"},
        cross_interpreter={"established": False},
    )
    failures = []
    for name, section in (("execution", execution), ("environment", environment), ("sync", sync)):
        if not section.get("pass"):
            failures.append(name + "_court_failed")
    if adjudication.get("disposition") != "NOT_ESTABLISHED":
        failures.append("adjudicator did not preserve NOT_ESTABLISHED")
    out = {
        "schema": "ugk.adversarial-grade.turn2-court.v1",
        "pass": not failures,
        "failures": failures,
        "subject_realization_commitment": commit,
        "execution": execution,
        "environment": environment,
        "synchronization": sync,
        "crypto": crypto,
        "adjudication": adjudication,
        "claim": "NOT_ESTABLISHED",
        "reason": "Turn 2 closes shipped-Python execution routing, environment evidence semantics and release synchronization; hardened signer realization and independent cross-interpreter/environment verification remain unestablished.",
    }
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
