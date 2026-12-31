"""v0.2.0 adversarial-profile subject-separation contract.

Proves that generic release/profile readiness cannot be confused with concrete
per-deployment adversarial standing.  This gate is frame-stationary verification of
existing C0 obligations; it adds no invariant, schema field or LEGEND term.
"""
from ugk.assurance.release_profile import assess_release_profile_readiness, scope_deployment_adjudication
from ugk.assurance.adjudicator import adjudicate_adversarial_grade


def run():
    all_support = {
        "crypto_capability_contract": True,
        "environment_evidence_contract": True,
        "governed_verifier_admission_contract": True,
        "authority_anti_laundering": True,
        "canonicalization_falsification": True,
        "execution_bypass_court": True,
        "release_sync_enforced": True,
        "independent_verifier_boundary": True,
        "exact_evidence_staleness": True,
    }
    profile = assess_release_profile_readiness(all_support)
    if profile.get("disposition") != "ESTABLISHED" or not profile.get("profile_ready"):
        return False, "complete release-profile support did not establish profile readiness"
    if profile.get("deployment_adversarial_grade_eligible"):
        return False, "generic release profile illegally acquired deployment standing"

    missing = dict(all_support); missing["environment_evidence_contract"] = False
    if assess_release_profile_readiness(missing).get("disposition") != "NOT_ESTABLISHED":
        return False, "missing profile contract did not preserve NOT_ESTABLISHED"

    # Even a fully green underlying assurance adjudication is explicitly scoped to a concrete deployment.
    adjud = adjudicate_adversarial_grade(
        crypto={"adversarial_grade_eligible": True},
        environment={"adversarial_grade_eligible": True},
        execution={"pass": True},
        synchronization={"pass": True, "release_enforced": True},
        cross_interpreter={"established": True},
    )
    scoped = scope_deployment_adjudication(adjud, deployment_subject_commitment="fixture-deployment")
    if scoped.get("disposition") != "ESTABLISHED" or not scoped.get("adversarial_grade_eligible"):
        return False, "deployment-scoped established adjudication did not remain established"
    if not scoped.get("release_globalization_forbidden") or scoped.get("standing_effect") != "DEPLOYMENT_SCOPED_ASSURANCE_ONLY":
        return False, "deployment standing was not explicitly bounded"

    absent_env = adjudicate_adversarial_grade(
        crypto={"adversarial_grade_eligible": True},
        environment={"adversarial_grade_eligible": False},
        execution={"pass": True},
        synchronization={"pass": True, "release_enforced": True},
        cross_interpreter={"established": True},
    )
    if scope_deployment_adjudication(absent_env).get("disposition") != "NOT_ESTABLISHED":
        return False, "deployment without environment standing did not remain NOT_ESTABLISHED"

    return True, "release profile readiness and deployment adversarial standing are ontologically separated"


if __name__ == "__main__":
    ok, detail = run(); print("PASS" if ok else "FAIL", detail); raise SystemExit(0 if ok else 1)
