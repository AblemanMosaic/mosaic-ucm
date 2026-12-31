#!/usr/bin/env python3
"""Turn 6 release/profile readiness court.

This court establishes only the reusable UGK release's adversarial-profile contract.
It deliberately does not grant adversarial-grade standing to any concrete deployment.
Exact packaged-byte cross-interpreter recurrence is an external custody condition added
by the final mint court after deterministic packaging.
"""
from __future__ import annotations
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(ROOT)+os.pathsep+os.environ.get("PYTHONPATH", ""))


def run_json(rel: str) -> dict:
    p = ROOT / rel
    proc = subprocess.run([sys.executable, str(p)], cwd=ROOT, env=ENV,
                          capture_output=True, text=True)
    try:
        data = json.loads(proc.stdout)
        semantic = proc.returncode == 0 and bool(data.get("pass"))
    except Exception:
        data = {"stdout": proc.stdout[-4000:], "stderr": proc.stderr[-4000:]}
        semantic = proc.returncode == 0 and "PASS" in proc.stdout
    return {"path": rel, "returncode": proc.returncode, "pass": semantic, "result": data}


def main() -> int:
    from ugk.assurance.release_profile import assess_release_profile_readiness, scope_deployment_adjudication
    from ugk.assurance.adjudicator import adjudicate_adversarial_grade
    from ugk.conformance.adversarial_profile_contract_gate import run as subject_gate

    t1 = run_json("tools/adversarial/turn1_foundational_court.py")
    t2 = run_json("tools/adversarial/turn2_execution_environment_court.py")
    t3 = run_json("tools/adversarial/turn3_adversarial_court.py")
    t5 = run_json("tools/adversarial/turn5_crypto_verifier_admission_court.py")
    sg_ok, sg_detail = subject_gate()

    # Map concrete court families to the C0-derived release contract.  Each boolean
    # below is evidence assembled by this court, not caller authority.
    evidence = {
        "crypto_capability_contract": bool(t5["pass"]),
        "environment_evidence_contract": bool(t2["pass"] and t3["pass"] and t5["pass"]),
        "governed_verifier_admission_contract": bool(t5["pass"]),
        "authority_anti_laundering": bool(t1["pass"] and t3["pass"]),
        "canonicalization_falsification": bool(t1["pass"] and t3["pass"]),
        "execution_bypass_court": bool(t2["pass"] and t3["pass"]),
        # Exact release synchronization is checked separately by the release gate;
        # here the prior court proves the mechanism and tamper refusal semantics.
        "release_sync_enforced": bool(t2["pass"] and t3["pass"]),
        "independent_verifier_boundary": (ROOT / "VERIFIER_BOUNDARY.md").is_file() and bool(t3["pass"]),
        "exact_evidence_staleness": bool(t2["pass"] and t3["pass"]),
    }
    profile = assess_release_profile_readiness(evidence)

    # Negative subject-control probe: the generic release MUST remain unable to
    # manufacture deployment standing when environment evidence is absent.
    deployment_raw = adjudicate_adversarial_grade(
        crypto={"adversarial_grade_eligible": True},
        environment={"adversarial_grade_eligible": False},
        execution={"pass": True},
        synchronization={"pass": True, "release_enforced": True},
        cross_interpreter={"established": True},
    )
    deployment = scope_deployment_adjudication(deployment_raw, deployment_subject_commitment="no-environment-evidence-fixture")

    failures = []
    for name, check in (("turn1", t1), ("turn2", t2), ("turn3", t3), ("turn5", t5)):
        if not check["pass"]:
            failures.append(name + "_regression_failed")
    if not sg_ok:
        failures.append("subject_separation_gate_failed")
    if profile.get("disposition") != "ESTABLISHED" or not profile.get("profile_ready"):
        failures.append("release_profile_not_established")
    if profile.get("deployment_adversarial_grade_eligible"):
        failures.append("release_profile_illegally_globalized_deployment_standing")
    if deployment.get("disposition") != "NOT_ESTABLISHED" or deployment.get("adversarial_grade_eligible"):
        failures.append("missing_deployment_environment_evidence_did_not_fail_closed")

    out = {
        "schema": "ugk.adversarial-grade.turn6-release-profile-court.v1",
        "pass": not failures,
        "failures": failures,
        "release_profile_readiness": profile,
        "deployment_without_environment_evidence": deployment,
        "subject_separation_gate": {"pass": bool(sg_ok), "detail": sg_detail},
        "source_courts": {"turn1": t1, "turn2": t2, "turn3": t3, "turn5": t5},
        "claim": "RELEASE_PROFILE_ESTABLISHED" if not failures else "NOT_ESTABLISHED",
        "claim_ceiling": "GENERIC_UGK_ADVERSARIAL_PROFILE_SUPPORT; CONCRETE_DEPLOYMENT_STANDING_SEPARATE",
        "external_mint_condition": "EXACT_PACKAGED_BYTES_MUST_RECUR_ON_REQUIRED_CPYTHON_3.12_AND_3.13_LANES",
    }
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
