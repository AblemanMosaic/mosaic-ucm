"""Offline read-only CCP policy test vector with fixed epochs. Never a launch permit."""
from __future__ import annotations



from uclop.canonical import root
from ucm.ccp_admissibility import (
    build_admissibility_projection,
    build_chc_thr_correspondence,
    build_current_use_snapshot,
    build_enforcement_perimeter,
    build_evidence_snapshot,
    build_jurisdiction_profile,
    evaluate_current_admissibility,
    validate_admissibility_decision,
    validate_admissibility_projection,
    validate_chc_thr_correspondence,
    validate_current_use_snapshot,
    validate_enforcement_perimeter,
    validate_evidence_snapshot,
    validate_jurisdiction_profile,
)


SUBJECT_ROOT = "d092c40a34aa50c74f0bc5d67a32f505ddd8c044650f1e19d7649cea5eaf6720"
STATE_ROOT = root({"exact_archive_sha256": SUBJECT_ROOT})
SEMANTIC_ROOT = root({"program": "Calculator", "version": "v0.3", "revision": "r030-fix1"})
POLICY_ROOT = root({"policy": "ccp-local-use", "revision": 1})
SCHEMA_ROOT = root({"schema_registry": "ccp-local", "revision": 1})
TRUST_ROOT = root({"trust": "local-custody-only", "revision": 1})
CHECKPOINT_ROOT = root({"checkpoint": 7})


def status_evidence(*, revocation_status: str = "CURRENT_CLEAR",
                    schema_status: str = "CURRENT") -> tuple[list[dict], dict[str, str]]:
    ids = {domain: f"ccp.status.{domain}" for domain in (
        "checkpoint", "policy", "revocation", "schema", "semantic", "state")}
    observations = {
        "checkpoint": "CURRENT", "policy": "CURRENT",
        "revocation": "REVOKED" if revocation_status == "REVOKED" else "CURRENT_CLEAR",
        "schema": "CURRENT", "semantic": "CURRENT", "state": "CURRENT",
    }
    rows = []
    for domain, evidence_id in ids.items():
        verification = "PASS"
        if domain == "revocation" and revocation_status == "UNAVAILABLE":
            verification = "UNAVAILABLE"
        if domain == "schema" and schema_status == "UNRESOLVED":
            verification = "UNRESOLVED"
        valid_until = 119 if ((domain == "schema" and schema_status == "STALE")
                              or (domain == "revocation" and revocation_status == "STALE")) else 140
        rows.append({
            "evidence_id": evidence_id,
            "evidence_kind": f"STATUS_{domain.upper()}",
            "subject_root": SUBJECT_ROOT,
            "evidence_root": root({"status-evidence": domain,
                                   "observation": observations[domain]}),
            "source_mode": "LOCAL", "verification_status": verification,
            "observed_epoch": 118, "valid_until_epoch": valid_until,
            "admissibility_status_claim": {
                "domain": domain, "observed_status": observations[domain],
            },
        })
    return rows, ids


def fixture(*, snapshot_id: str = "ccp.snapshot.current",
            revocation_status: str = "CURRENT_CLEAR",
            schema_status: str = "CURRENT",
            operation: str = "USE.EXACT.ARTIFACT",
            unresolved_requirements: list[str] | None = None) -> dict:
    profile = build_jurisdiction_profile(
        profile_id="ccp.local-information-only",
        application_id="MOSAIC.CALCULATOR",
        subject_root=SUBJECT_ROOT,
        state_boundary_id="calculator-r030-fix1-hosted",
        state_root=STATE_ROOT,
        manifest_root=root({"packet_manifest": SUBJECT_ROOT}),
        path_policy="EXACT_ARCHIVE_MEMBERS_V1",
        governance_jurisdiction_root=root({"jurisdiction": "local.ccp"}),
        bound_policy_root=POLICY_ROOT,
        bound_schema_registry_root=SCHEMA_ROOT,
        bound_trust_root=TRUST_ROOT,
        transition_rule_root=root({"transition": "explicit-successor-only"}),
        allowed_operations=[operation],
        evidence_modes=["LOCAL"],
    )
    perimeter = build_enforcement_perimeter(
        perimeter_id="ccp.local.launch-adapter",
        jurisdiction_profile_root=profile["jurisdiction_profile_root"],
        adapter_root=root({"adapter": "ccp-fixture-adapter"}),
        intercepted_operations=[operation],
        excluded_bypass_classes=["DIRECT_UNMEDIATED_EXECUTION"],
        continuing_use_policy="LAUNCH_ONLY_RECHECK_REQUIRED",
        qualification_status="QUALIFIED_SCOPED",
    )
    correspondence = build_chc_thr_correspondence(
        correspondence_id="ccp.chc-thr.local-v1",
        correspondence_version="v0.1",
        chc_source_root=root({"source": "CHC-paper-pinned"}),
        chc_profile_root=root({"profile": "Calculator-CHC-profile"}),
        thr_contract_root=root({"contract": "UCM-THR-v0.1"}),
    )
    evidence_rows, status_ids = status_evidence(
        revocation_status=revocation_status, schema_status=schema_status)
    evidence = build_evidence_snapshot(
        snapshot_id=snapshot_id,
        subject_root=SUBJECT_ROOT,
        state_identity_root=STATE_ROOT,
        semantic_identity_root=SEMANTIC_ROOT,
        jurisdiction_profile_root=profile["jurisdiction_profile_root"],
        enforcement_perimeter_root=perimeter["enforcement_perimeter_root"],
        active_policy_root=POLICY_ROOT,
        active_schema_registry_root=SCHEMA_ROOT,
        active_trust_root=TRUST_ROOT,
        checkpoint_root=CHECKPOINT_ROOT,
        checkpoint_sequence=7,
        persistent_maximum_sequence=7,
        authenticated_epoch=120,
        evidence=evidence_rows,
        status_evidence_ids=status_ids,
        unresolved_requirements=[] if unresolved_requirements is None
        else unresolved_requirements,
    )
    use = build_current_use_snapshot(
        request_id=f"use.{snapshot_id}",
        operation=operation,
        subject_root=SUBJECT_ROOT,
        target_root=SUBJECT_ROOT,
        handler_root=root({"handler": "read-only-inspector"}),
        runtime_root=root({"runtime": "python-stdlib"}),
        dependency_closure_root=root({"dependencies": ["python-stdlib"]}),
        state_identity_root=STATE_ROOT,
        semantic_identity_root=SEMANTIC_ROOT,
        jurisdiction_profile_root=profile["jurisdiction_profile_root"],
        enforcement_perimeter_root=perimeter["enforcement_perimeter_root"],
        correspondence_root=correspondence["correspondence_root"],
        evidence_snapshot_root=evidence["evidence_snapshot_root"],
        active_policy_root=POLICY_ROOT,
        active_schema_registry_root=SCHEMA_ROOT,
        active_trust_root=TRUST_ROOT,
        checkpoint_root=CHECKPOINT_ROOT,
        authenticated_epoch=120,
        requested_effect_classes=["READ_ONLY"],
        max_steps=1000,
        max_evidence_rows=8,
    )
    anchors = {
        "expected_subject_root": SUBJECT_ROOT,
        "expected_jurisdiction_profile_root": profile["jurisdiction_profile_root"],
        "expected_enforcement_perimeter_root": perimeter["enforcement_perimeter_root"],
        "expected_correspondence_root": correspondence["correspondence_root"],
        "expected_policy_root": POLICY_ROOT,
        "expected_schema_registry_root": SCHEMA_ROOT,
        "expected_trust_root": TRUST_ROOT,
        "expected_checkpoint_root": CHECKPOINT_ROOT,
    }
    decision = evaluate_current_admissibility(
        current_use_snapshot=use,
        evidence_snapshot=evidence,
        jurisdiction_profile=profile,
        enforcement_perimeter=perimeter,
        correspondence=correspondence,
        **anchors,
    )
    projection = build_admissibility_projection(
        decision=decision,
        current_use_snapshot=use,
        evidence_snapshot=evidence,
        jurisdiction_profile=profile,
        enforcement_perimeter=perimeter,
        correspondence=correspondence,
        **anchors,
    )
    return {
        "profile": profile,
        "perimeter": perimeter,
        "correspondence": correspondence,
        "evidence": evidence,
        "use": use,
        "anchors": anchors,
        "decision": decision,
        "projection": projection,
    }


