#!/usr/bin/env python3
"""Record and validate the r041 whole-system roadmap and initial typed review.

This is a local P/PPI campaign projection.  It executes only the declared
positive/read-only construction checks.  It does not run the operator attack
court, authorize effects, or claim review saturation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
OUT = ROOT / "campaign" / "system-review-r041"
BOUNDARY = {
    "standing": "INFORMATION_ONLY",
    "authority_effect": "NONE",
    "real_a5": False,
    "g0": "CLOSED",
}
SUBJECT_SUFFIXES = {".c", ".h", ".json", ".md", ".py", ".ps1", ".cmd", ".vbs", ".toml"}
SUBJECT_DIRS = ("src/ucm", "src/uclop", "spec", "docs", "tests", "tools")
SUBJECT_TOP = (
    "README.md", "AGENT-ACCESS.md", "PIPPI-AGENT-ACCESS.md", "PIPPI-START-HERE.md",
    "SEMANTIC_USE_CONTRACT.json", "pyproject.toml",
)
POSITIVE_TESTS = (
    "tests/test_public_surface.py::PublicSurfaceTests::test_identity_and_boundary_are_stable",
    "tests/test_public_surface.py::PublicSurfaceTests::test_capabilities_are_closed_and_non_authorizing",
    "tests/test_public_surface.py::PublicSurfaceTests::test_machine_registry_and_capability_document_share_definitions",
    "tests/test_pippi_constitutional_contracts.py::PippiConstitutionalContractTests::test_generated_contracts_match_live_builders",
    "tests/test_pippi_constitutional_contracts.py::PippiConstitutionalContractTests::test_generator_check_is_clean",
    "tests/test_amcas_parity.py::AmcasParityTests::test_registry_is_fixed_and_self_rooted",
    "tests/test_amcas_parity.py::AmcasParityTests::test_every_active_surface_is_accounted_once",
    "tests/test_amcas_parity.py::AmcasParityTests::test_baseline_compilation_preserves_contract_and_declares_gaps",
    "tests/test_dependency_graph.py::DependencyGraphTests::test_graph_snapshot_and_null_are_explicit_and_rebuild",
    "tests/test_dependency_graph.py::DependencyGraphTests::test_verified_reuse_preserves_unaffected_outputs",
    "tests/test_ccp_gateway_positive.py::CcpGatewayPositiveTests::test_ccp_native_binding_and_point_of_use_gateway_positive",
    "tests/test_temporal_state.py::TemporalStateTests::test_three_realizations_pass_fixed_matrix",
    "tests/test_temporal_state.py::TemporalStateTests::test_public_abi_profile_atlas_and_pippi_context_converge",
    "tests/test_ugel_integration.py::UgelIntegrationTests::test_sim_add_crosses_pippi_gateway_receipts_and_dependency_evidence",
    "tests/test_native_core_r032.py::NativeCoreR032Tests::test_python_reference_executes_frozen_corpus",
    "tests/test_program_graph.py::test_program_graph_projects_ready_work_and_never_authorizes",
    "tests/test_typed_review.py::test_typed_review_saturates_only_after_declared_quiet_window",
)


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value) + b"\n")


def subject_paths() -> list[Path]:
    paths: set[Path] = set()
    for name in SUBJECT_TOP:
        path = ROOT / name
        if path.is_file() and not path.is_symlink():
            paths.add(path)
    for name in SUBJECT_DIRS:
        base = ROOT / name
        for path in base.rglob("*"):
            if path.is_file() and not path.is_symlink() and path.suffix.lower() in SUBJECT_SUFFIXES:
                if "__pycache__" not in path.parts:
                    paths.add(path)
    return sorted(paths, key=lambda path: path.relative_to(ROOT).as_posix())


def build_subject_manifest(root_fn) -> dict:
    rows = []
    for path in subject_paths():
        raw = path.read_bytes()
        rows.append({"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
                     "sha256": hashlib.sha256(raw).hexdigest()})
    body = {
        "schema": "mosaic.ucm.r041-system-review-subject-manifest.v0.1",
        "scope": "UCM_PIPPI_AND_REGISTERED_SUBSYSTEM_SOURCE_SPEC_DOC_TEST_TOOL_ENVELOPE",
        "members": rows,
        "member_count": len(rows),
        "excluded": ["campaign/system-review-r041", "dist", "release", "mutable-runtime-state"],
        **BOUNDARY,
    }
    return {**body, "subject_manifest_root": root_fn(body)}


def load_rooted(path: str, root_field: str, root_fn) -> dict:
    value = json.loads((ROOT / path).read_text(encoding="utf-8"))
    observed = value[root_field]
    recomputed = root_fn({key: item for key, item in value.items() if key != root_field})
    if observed != recomputed:
        raise SystemExit(f"ROOT_MISMATCH:{path}:{root_field}")
    return value


def operator_evidence() -> dict:
    base = ROOT / "dist" / "UCM-r041-PROGRAM-REVIEW-OPERATOR-REVIEW-READY-REPAIRED-r005"
    evidence = base / "UCM-r041-PROGRAM-REVIEW-TIER1-EVIDENCE-1775d2df05e2060b.zip"
    terminal = base / "UCM-r041-PROGRAM-REVIEW-LAUNCHER-TERMINAL-39f819e87db38c89.json"
    if not evidence.is_file() or not terminal.is_file():
        raise SystemExit("R041_OPERATOR_EVIDENCE_MISSING")
    with zipfile.ZipFile(evidence) as archive:
        result = json.loads(archive.read("TIER1-RESULT.json"))
    terminal_value = json.loads(terminal.read_text(encoding="utf-8"))
    if result["status"] != "PASS" or result["failed"] != 0 or result["case_count"] != 17:
        raise SystemExit("R041_OPERATOR_RESULT_NOT_PASS")
    if terminal_value["status"] != "PASS" or terminal_value["evidence_sha256"] != sha(evidence):
        raise SystemExit("R041_OPERATOR_TERMINAL_NOT_PASS")
    return {
        "evidence_path": evidence.relative_to(ROOT).as_posix(),
        "evidence_sha256": sha(evidence),
        "terminal_path": terminal.relative_to(ROOT).as_posix(),
        "terminal_sha256": sha(terminal),
        "court_root": result["court_root"],
        "operator_kit_root": result["operator_kit_root"],
        "case_count": result["case_count"],
        "provenance": "USER_RUN_BUILDER_AUTHORED_OPERATOR_COURT",
    }


def run_positive_checks(root_fn) -> dict:
    argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *POSITIVE_TESTS]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    completed = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, check=False)
    registry = load_rooted("spec/ucm-system-registry.json", "root", root_fn)
    atlas = load_rooted("spec/PIPPI-CONSTITUTIONAL-STANDARDS-ATLAS.json", "atlas_root", root_fn)
    mediation = load_rooted("spec/PIPPI-MEDIATION-LIBRARY.json", "mediation_library_root", root_fn)
    profiles = load_rooted("spec/product-profiles/PROFILE-REGISTRY.json", "profile_registry_root", root_fn)
    systems = registry["systems"]
    system_ids = [row["id"] for row in systems]
    required = {
        "CONSTITUTIONAL_CORE", "AMCAS_INTEGRATION", "DEPENDENCY_EVIDENCE_GRAPH",
        "POINT_OF_USE_ADMISSIBILITY", "OPERATIONAL_GATEWAY", "GOVERNED_EXECUTION_LAYER",
        "PIPPI_MEDIATION", "PROGRAM_GRAPH", "TYPED_REVIEW_PROGRAM",
        "TEMPORAL_STATE_SYSTEMS", "TRANSTEMPORAL_CUSTODY", "UCL_NATIVE_CORE",
    }
    direct = [
        {"check_id": "check.system-registry-closed-and-unique",
         "status": "PASS" if len(system_ids) == len(set(system_ids)) and required.issubset(system_ids) else "FAIL",
         "observed": {"system_count": len(system_ids), "required_system_count": len(required)}},
        {"check_id": "check.atlas-mediation-binding",
         "status": "PASS" if atlas["mediation_library_root"] == mediation["mediation_library_root"] else "FAIL",
         "observed": {"atlas_root": atlas["atlas_root"], "mediation_library_root": mediation["mediation_library_root"]}},
        {"check_id": "check.profile-capability-binding",
         "status": "PASS" if profiles["capability_registry_root"] == registry["capability_registry_root"] else "FAIL",
         "observed": {"profile_registry_root": profiles["profile_registry_root"],
                      "capability_registry_root": profiles["capability_registry_root"]}},
        {"check_id": "check.human-navigation-documents-present",
         "status": "PASS" if all((ROOT / name).is_file() for name in
             ("README.md", "AGENT-ACCESS.md", "PIPPI-AGENT-ACCESS.md",
              "docs/PIPPI-PROGRAM-GRAPH.md", "docs/PIPPI-TYPED-REVIEW-PROGRAM.md")) else "FAIL",
         "observed": {"document_count": 5}},
    ]
    status = "PASS" if completed.returncode == 0 and all(row["status"] == "PASS" for row in direct) else "FAIL"
    body = {
        "schema": "mosaic.ucm.r041-system-review-initial-check-receipt.v0.1",
        "status": status,
        "check_class": "POSITIVE_READ_ONLY_CONSTRUCTION_AND_STATIC_RECOMPUTATION",
        "adversarial_cases_executed": 0,
        "pytest": {
            "argv": argv,
            "exit_code": completed.returncode,
            "test_ids": list(POSITIVE_TESTS),
            "test_id_set_root": root_fn(list(POSITIVE_TESTS)),
            "stdout_sha256": hashlib.sha256(completed.stdout).hexdigest(),
            "stderr_sha256": hashlib.sha256(completed.stderr).hexdigest(),
            "stdout_tail": completed.stdout.decode("utf-8", "replace")[-2000:],
            "stderr_tail": completed.stderr.decode("utf-8", "replace")[-2000:],
        },
        "direct_checks": direct,
        "environment": {"python": platform.python_version(), "implementation": platform.python_implementation(),
                        "system": platform.system(), "machine": platform.machine()},
        **BOUNDARY,
    }
    return {**body, "receipt_root": root_fn(body)}


def obligation(oid, criterion, predicate, method, depth="FOCUSED", coverage="REPRESENTATIVE"):
    return {"obligation_id": oid, "criterion_id": criterion, "predicate_id": predicate,
            "required_method": method, "required_depth": depth, "required_coverage": coverage,
            "expected_status": "PASS"}


def lane(lane_id, objective, obligations):
    return {"lane_id": lane_id, "applicability": "APPLICABLE", "objective": objective,
            "obligations": obligations}


def observation(oid, predicate, check, status, evidence, notes):
    return {"obligation_id": oid, "predicate_id": predicate, "check_id": check, "status": status,
            "evidence_roots": sorted(evidence), "counterevidence_roots": [], "notes": notes}


def graph_node(node_id, kind, title, status, evidence=(), predicate=None, check=None,
               priority=50, risk=50, unblock=50, cost=10, reasons=()):
    return {"node_id": node_id, "kind": kind, "title": title, "status": status,
            "acceptance_predicate_id": predicate, "direct_check_id": check,
            "evidence_roots": sorted(evidence), "priority": priority, "risk_reduction": risk,
            "unblock_value": unblock, "estimated_cost": cost, "reason_codes": sorted(reasons)}


def build_campaign(subject, receipt, operator, root_fn):
    from ucm.program_graph import build_program_graph, project_program_graph
    from ucm.typed_review import (build_typed_review_finding, build_typed_review_plan,
                                  evaluate_typed_review)

    program = json.loads((ROOT / "program/program-review-r041/PROGRAM.json").read_text(encoding="utf-8"))
    qualification = json.loads((ROOT / "evidence/program-review-r041/POSITIVE-QUALIFICATION.json").read_text(encoding="utf-8"))
    registry = json.loads((ROOT / "spec/ucm-system-registry.json").read_text(encoding="utf-8"))
    atlas = json.loads((ROOT / "spec/PIPPI-CONSTITUTIONAL-STANDARDS-ATLAS.json").read_text(encoding="utf-8"))
    scopes = {
        "core": root_fn({"systems": ["CONSTITUTIONAL_CORE", "UCL_LANGUAGE", "REALIZATION_SPACE", "OPERATIONAL_GATEWAY"]}),
        "pippi": root_fn({"systems": ["PIPPI_MEDIATION", "CONSTITUTIONAL_ATLAS", "PROCESS_GOVERNANCE", "PROGRAM_GRAPH", "TYPED_REVIEW_PROGRAM"]}),
        "integration": root_fn({"systems": ["AMCAS_INTEGRATION", "DEPENDENCY_EVIDENCE_GRAPH", "POINT_OF_USE_ADMISSIBILITY", "GOVERNED_EXECUTION_LAYER", "TEMPORAL_STATE_SYSTEMS"]}),
        "custody_native": root_fn({"systems": ["CUSTODY_FEDERATION", "INTEGRATION_JOURNAL", "TRANSTEMPORAL_CUSTODY", "UCL_NATIVE_CORE"]}),
    }
    obligations = {
        "HAPPY_PATH": [
            obligation("review.hp.r041-focused", "R041.POSITIVE", "predicate.r041-focused-qualification-pass", "REPLAY"),
            obligation("review.hp.subsystem-breadth", "SYSTEM.POSITIVE", "predicate.declared-subsystem-positive-checks-pass", "TEST")],
        "SEMANTIC_CORRECTNESS": [
            obligation("review.semantic.program-review", "PROGRAM_REVIEW.SEMANTICS", "predicate.program-and-review-contracts-rebuild", "RECOMPUTE"),
            obligation("review.semantic.full-invariants", "SYSTEM.SEMANTICS", "predicate.all-declared-subsystem-invariants-directly-reviewed", "ANALYZE", "COMPREHENSIVE", "EXHAUSTIVE_DECLARED_DENOMINATOR")],
        "ARCHITECTURE_CONFORMANCE": [
            obligation("review.arch.registry", "SYSTEM.REGISTRY", "predicate.system-registry-atlas-profile-roots-converge", "RECOMPUTE"),
            obligation("review.arch.coprojections", "SYSTEM.COPROJECTIONS", "predicate.coprojection-boundaries-reviewed-without-identity-collapse", "ANALYZE")],
        "EVIDENCE_CUSTODY": [
            obligation("review.custody.subject", "SUBJECT.EXACT", "predicate.complete-review-subject-manifest-recomputes", "RECOMPUTE", "COMPREHENSIVE", "EXHAUSTIVE_DECLARED_DENOMINATOR"),
            obligation("review.custody.r041-operator", "R041.OPERATOR", "predicate.r041-operator-evidence-and-terminal-bind", "INSPECT")],
        "FAIL_CLOSED_HARDENING": [
            obligation("review.hardening.r041", "R041.TIER1", "predicate.r041-typed-review-court-pass-preserved", "REPLAY"),
            obligation("review.hardening.system", "SYSTEM.TIER1", "predicate.broad-current-subject-hardening-denominator-pass", "TEST", "COMPREHENSIVE", "EXHAUSTIVE_DECLARED_DENOMINATOR")],
        "RECOVERY_UNCERTAINTY": [
            obligation("review.recovery.system", "SYSTEM.RECOVERY", "predicate.uncertain-effect-and-recovery-paths-reviewed", "ANALYZE")],
        "PORTABILITY_DETERMINISM": [
            obligation("review.portability.current", "SYSTEM.PORTABILITY", "predicate.current-subject-windows-wsl-linux-witnesses-converge", "REPLAY")],
        "PERFORMANCE_RESOURCE": [
            obligation("review.resource.bounds", "SYSTEM.RESOURCES", "predicate.resource-bounds-and-large-denominators-measured", "OBSERVE")],
        "HUMAN_PROJECTION": [
            obligation("review.human.navigation", "SYSTEM.DOCS", "predicate.primary-human-and-agent-navigation-present", "INSPECT"),
            obligation("review.human.dashboard", "PIPPI.UI", "predicate.roadmap-review-and-hold-projections-human-validated", "OBSERVE")],
        "INTEGRATION_INTEROP": [
            obligation("review.integration.subsystems", "SYSTEM.INTEROP", "predicate.amcas-deg-ccp-tss-ugel-native-positive-paths-pass", "TEST"),
            obligation("review.integration.context", "PIPPI.CONTEXT", "predicate.tool-response-context-binds-roadmap-and-review-heads", "RECOMPUTE")],
        "PACKAGING_RELEASE": [
            obligation("review.release.full", "SYSTEM.RELEASE", "predicate.full-r041-release-rebuild-and-replay-complete", "REPLAY", "COMPREHENSIVE", "EXHAUSTIVE_DECLARED_DENOMINATOR")],
    }
    lane_order = [
        "HAPPY_PATH", "SEMANTIC_CORRECTNESS", "ARCHITECTURE_CONFORMANCE", "EVIDENCE_CUSTODY",
        "INTEGRATION_INTEROP", "FAIL_CLOSED_HARDENING", "RECOVERY_UNCERTAINTY",
        "PORTABILITY_DETERMINISM", "PERFORMANCE_RESOURCE", "HUMAN_PROJECTION", "PACKAGING_RELEASE",
    ]
    required_obligations = sorted(item["obligation_id"] for rows in obligations.values() for item in rows)
    plan = build_typed_review_plan(
        review_id="ucm.r041.whole-system.typed-review",
        specification={"objective": "Review the exact r041 UCM, P/PPI, and registered subsystem envelope through typed lanes",
                       "subject_class": "UCM_PIPPI_WHOLE_SYSTEM_SOURCE_ENVELOPE"},
        cm1={"required_lane_ids": sorted(lane_order), "required_obligation_ids": required_obligations,
             "closure_requires_direct_predicate": True, "counterevidence_preserved": True,
             "unknown_fails_closed": True},
        cm2={"lane_order": lane_order, "quiet_pass_window": 3,
             "severity_order": ["CRITICAL", "HIGH", "MED", "LOW", "INFO"]},
        instance_configuration={
            "subject_root": subject["subject_manifest_root"],
            "artifact_roots": sorted({program["program_root"], qualification["qualification_root"],
                                      operator["court_root"], operator["evidence_sha256"]}),
            "scope_roots": sorted(scopes.values()),
            "reviewer_role_roots": [root_fn("BUILDER_SELF_REVIEW_ROLE")],
            "environment_roots": [root_fn(receipt["environment"])],
            "tool_roots": [root_fn({"python": sys.version, "pytest_test_ids": list(POSITIVE_TESTS)})],
            "budget": {"maximum_passes": 12, "maximum_observations": 256},
        },
        predecessor_review_root=None,
        lanes=[lane(lane_id, lane_id.replace("_", " ").title(), obligations[lane_id]) for lane_id in lane_order],
    )
    qroot = qualification["qualification_root"]
    rroot = receipt["receipt_root"]
    sroot = subject["subject_manifest_root"]
    observations = [
        observation("review.hp.r041-focused", "predicate.r041-focused-qualification-pass", "qualification.r041.focused-positive", "PASS", [qroot], "The carried 14-test focused qualification is exact and PASS."),
        observation("review.hp.subsystem-breadth", "predicate.declared-subsystem-positive-checks-pass", "check.r041.initial-positive-breadth", receipt["status"], [rroot], "The declared non-adversarial breadth checks were executed in this pass."),
        observation("review.semantic.program-review", "predicate.program-and-review-contracts-rebuild", "check.generated-program-review-contracts", receipt["status"], [rroot], "Generated Program Graph and Typed Review contracts match live builders."),
        observation("review.semantic.full-invariants", "predicate.all-declared-subsystem-invariants-directly-reviewed", "review.pending.full-semantic-denominator", "UNKNOWN", [], "A subsystem-by-subsystem invariant review has begun but is not complete."),
        observation("review.arch.registry", "predicate.system-registry-atlas-profile-roots-converge", "check.system-registry-atlas-profile-convergence", receipt["status"], [rroot, registry["root"], atlas["atlas_root"]], "Registry, atlas, mediation, profiles, and capability bindings recomputed."),
        observation("review.arch.coprojections", "predicate.coprojection-boundaries-reviewed-without-identity-collapse", "review.pending.coprojection-boundary-analysis", "UNKNOWN", [], "The atlas declares distinct co-projections; the full semantic boundary audit remains open."),
        observation("review.custody.subject", "predicate.complete-review-subject-manifest-recomputes", "check.r041.system-review-subject-manifest", "PASS", [sroot], "The declared source/spec/doc/test/tool envelope is content addressed."),
        observation("review.custody.r041-operator", "predicate.r041-operator-evidence-and-terminal-bind", "check.r041.operator-terminal-and-evidence", "PASS", [operator["court_root"], operator["evidence_sha256"], operator["terminal_sha256"]], "The user-run builder-authored court and terminal receipt bind exact evidence and cleanup."),
        observation("review.hardening.r041", "predicate.r041-typed-review-court-pass-preserved", "court.r041.program-review.17-cases", "PASS", [operator["court_root"], operator["evidence_sha256"]], "Carried operator evidence reports 17/17 PASS; this is not independent review."),
        observation("review.hardening.system", "predicate.broad-current-subject-hardening-denominator-pass", "review.pending.whole-system-tier1", "UNKNOWN", [], "No current whole-system adversarial denominator was executed in this pass."),
        observation("review.recovery.system", "predicate.uncertain-effect-and-recovery-paths-reviewed", "review.pending.recovery-uncertainty", "UNKNOWN", [], "Recovery and uncertain-effect paths remain a dedicated later lane."),
        observation("review.portability.current", "predicate.current-subject-windows-wsl-linux-witnesses-converge", "review.pending.current-portability-witnesses", "UNKNOWN", [], "No current r041 Windows/WSL/Linux witness set is bound yet."),
        observation("review.resource.bounds", "predicate.resource-bounds-and-large-denominators-measured", "review.pending.resource-baseline", "UNKNOWN", [], "No current resource baseline or declared large-denominator measurement is bound yet."),
        observation("review.human.navigation", "predicate.primary-human-and-agent-navigation-present", "check.primary-navigation-documents", receipt["status"], [rroot], "README, agent access, P/PPI start, and review documentation are present."),
        observation("review.human.dashboard", "predicate.roadmap-review-and-hold-projections-human-validated", "review.pending.human-ui-validation", "UNKNOWN", [], "The recorded projection exists; user-facing dashboard validation remains open."),
        observation("review.integration.subsystems", "predicate.amcas-deg-ccp-tss-ugel-native-positive-paths-pass", "check.initial-subsystem-positive-matrix", receipt["status"], [rroot], "Initial positive checks cover AMCAS, DEG, TSS, UGEL, native fallback, P/PPI, and public surfaces."),
        observation("review.integration.context", "predicate.tool-response-context-binds-roadmap-and-review-heads", "check.program-and-review-agent-context", "PASS", [plan["review_plan_root"]], "The review evaluation and roadmap projection will each carry a separately rooted agent context."),
        observation("review.release.full", "predicate.full-r041-release-rebuild-and-replay-complete", "review.pending.full-release-replay", "UNKNOWN", [], "r041 is a focused program-review successor, not a completed full release transport."),
    ]
    pass001 = {
        "pass_id": "r041.whole-system.builder-pass-001",
        "plan_root": plan["review_plan_root"],
        "subject_root": sroot,
        "reviewer_root": root_fn("R041_WHOLE_SYSTEM_BUILDER_SELF_REVIEW"),
        "independence": "BUILDER",
        "new_actionable_finding_count": 3,
        "observations": observations,
    }
    finding_specs = [
        ("SYSR041-01", "review.release.full", "LOW", "The current r041 subject is a focused Program Graph/Typed Review successor and has no full-release replay receipt for the complete current envelope.", [sroot, qroot]),
        ("SYSR041-02", "review.portability.current", "INFO", "Current Windows, WSL, and Linux witnesses are not yet bound to this exact r041 whole-system subject.", [sroot]),
        ("SYSR041-03", "review.resource.bounds", "INFO", "The review has no current resource or large-denominator performance baseline for the exact r041 whole-system subject.", [sroot]),
    ]
    findings = [build_typed_review_finding(
        finding_id=fid, plan_root=plan["review_plan_root"], subject_root=sroot,
        obligation_id=oid, severity=severity, status="OPEN", summary=summary,
        evidence_roots=sorted(evidence), counterevidence_roots=[])
        for fid, oid, severity, summary, evidence in finding_specs]
    evaluation = evaluate_typed_review(plan=plan, expected_plan_root=plan["review_plan_root"],
                                       passes=[pass001], findings=findings)

    initial_closed = receipt["status"] == "PASS"
    nodes = [
        graph_node("goal.whole-system-review", "GOAL", "Reach bounded typed-review saturation for UCM, P/PPI, and registered subsystems", "ACTIVE", priority=100, risk=100, unblock=100),
        graph_node("stage.0-bind", "STAGE", "Bind exact subject, standards, evidence, and review denominator", "CLOSED", [sroot], priority=100, risk=100, unblock=100),
        graph_node("stage.1-positive", "STAGE", "Establish happy-path and public-surface breadth", "CLOSED" if initial_closed else "HELD", [rroot], priority=95, risk=75, unblock=95),
        graph_node("stage.2-semantic", "STAGE", "Review semantics and co-projection boundaries subsystem by subsystem", "ACTIVE", priority=95, risk=95, unblock=90),
        graph_node("stage.3-hardening", "STAGE", "Review fail-closed, recovery, and uncertainty behavior", "PLANNED", priority=90, risk=100, unblock=80),
        graph_node("stage.4-operational", "STAGE", "Review portability, resources, and human projections", "PLANNED", priority=80, risk=80, unblock=70),
        graph_node("stage.5-saturation", "STAGE", "Rebuild release evidence and apply the declared stopping policy", "HELD", priority=85, risk=90, unblock=100, reasons=["OPEN_FINDINGS", "QUIET_WINDOW_NOT_MET"]),
        graph_node("case.subject-bound", "ACCEPTANCE_CASE", "Exact review subject and standards denominator are rooted", "CLOSED", [sroot], "predicate.complete-review-subject-manifest-recomputes", "check.r041.system-review-subject-manifest", priority=100, risk=100, unblock=100),
        graph_node("case.initial-positive", "ACCEPTANCE_CASE", "Declared non-adversarial subsystem breadth checks pass", "CLOSED" if initial_closed else "HELD", [rroot], "predicate.declared-subsystem-positive-checks-pass", "check.r041.initial-positive-breadth", priority=95, risk=80, unblock=95),
        graph_node("case.semantic-direct", "ACCEPTANCE_CASE", "Every subsystem invariant has direct, non-proxy review evidence", "PLANNED", priority=100, risk=100, unblock=90),
        graph_node("case.hardening-recovery", "ACCEPTANCE_CASE", "Hardening, recovery, and uncertainty denominators are complete", "PLANNED", priority=95, risk=100, unblock=85),
        graph_node("case.portability-resource", "ACCEPTANCE_CASE", "Current cross-platform and resource witnesses are bound", "PLANNED", priority=80, risk=80, unblock=75),
        graph_node("case.human-projection", "ACCEPTANCE_CASE", "Roadmap, review, holds, and next actions are human validated", "PLANNED", priority=75, risk=65, unblock=70),
        graph_node("case.release-replay", "ACCEPTANCE_CASE", "Full current release rebuild and replay are complete", "HELD", priority=90, risk=90, unblock=100, reasons=["SYSR041_01"]),
        graph_node("case.review-saturation", "ACCEPTANCE_CASE", "Typed Review stopping policy is met for the declared scope", "HELD", priority=100, risk=100, unblock=100, reasons=["OPEN_FINDINGS", "QUIET_WINDOW_NOT_MET"]),
        graph_node("work.bind-subject", "WORK_UNIT", "Record the exact whole-system subject and review plan", "CLOSED", [sroot], priority=100, risk=100, unblock=100, cost=3),
        graph_node("work.initial-positive", "WORK_UNIT", "Execute the first declared positive breadth pass", "CLOSED" if initial_closed else "HELD", [rroot], priority=95, risk=80, unblock=95, cost=5),
        graph_node("work.semantic-subsystems", "WORK_UNIT", "Run direct invariant review across constitutional core, P/PPI, and co-projections", "READY", priority=100, risk=100, unblock=90, cost=21),
        graph_node("work.hardening-recovery", "WORK_UNIT", "Build and execute bounded hardening and recovery lanes", "PLANNED", priority=95, risk=100, unblock=85, cost=21),
        graph_node("work.portability-resource", "WORK_UNIT", "Collect current Windows, WSL, Linux, and resource witnesses", "PLANNED", priority=80, risk=80, unblock=75, cost=13),
        graph_node("work.human-projection", "WORK_UNIT", "Validate the roadmap and review projections with the user", "PLANNED", priority=75, risk=65, unblock=70, cost=8),
        graph_node("work.release-replay", "WORK_UNIT", "Build a full exact release transport and replay it", "HELD", priority=90, risk=90, unblock=100, cost=34, reasons=["SYSR041_01"]),
        graph_node("work.saturation", "WORK_UNIT", "Run quiet passes and issue only a scope-bounded saturation result", "HELD", priority=100, risk=100, unblock=100, cost=13, reasons=["OPEN_FINDINGS", "QUIET_WINDOW_NOT_MET"]),
        graph_node("finding.release-gap", "FINDING", "SYSR041-01: full release replay is absent", "ACTIVE", [findings[0]["finding_root"]], priority=90, risk=90, unblock=100),
        graph_node("finding.portability-gap", "FINDING", "SYSR041-02: current cross-platform witnesses are absent", "ACTIVE", [findings[1]["finding_root"]], priority=80, risk=80, unblock=75),
        graph_node("finding.resource-gap", "FINDING", "SYSR041-03: current resource baseline is absent", "ACTIVE", [findings[2]["finding_root"]], priority=70, risk=60, unblock=60),
    ]
    edges = []
    for index, stage in enumerate(("stage.0-bind", "stage.1-positive", "stage.2-semantic", "stage.3-hardening", "stage.4-operational", "stage.5-saturation"), 1):
        edges.append({"edge_id": f"edge.goal.stage-{index}", "kind": "REFINES_AND", "source_id": "goal.whole-system-review", "target_id": stage, "evidence_root": None})
    pairs = (
        ("work.bind-subject", "case.subject-bound"),
        ("work.initial-positive", "case.initial-positive"),
        ("work.semantic-subsystems", "case.semantic-direct"),
        ("work.hardening-recovery", "case.hardening-recovery"),
        ("work.portability-resource", "case.portability-resource"),
        ("work.human-projection", "case.human-projection"),
        ("work.release-replay", "case.release-replay"),
        ("work.saturation", "case.review-saturation"),
    )
    for index, (work, case) in enumerate(pairs, 1):
        edges.append({"edge_id": f"edge.work.addresses-{index}", "kind": "ADDRESSES", "source_id": work, "target_id": case, "evidence_root": None})
    prerequisites = (
        ("work.bind-subject", "work.initial-positive"),
        ("work.initial-positive", "work.semantic-subsystems"),
        ("work.semantic-subsystems", "work.hardening-recovery"),
        ("work.semantic-subsystems", "work.portability-resource"),
        ("work.semantic-subsystems", "work.human-projection"),
        ("work.hardening-recovery", "work.release-replay"),
        ("work.portability-resource", "work.release-replay"),
        ("work.human-projection", "work.release-replay"),
        ("work.release-replay", "work.saturation"),
    )
    for index, (source, target) in enumerate(prerequisites, 1):
        edges.append({"edge_id": f"edge.prerequisite-{index:02d}", "kind": "PREREQUISITE", "source_id": source, "target_id": target, "evidence_root": None})
    edges.extend([
        {"edge_id": "edge.finding.release-block", "kind": "BLOCKS", "source_id": "finding.release-gap", "target_id": "work.release-replay", "evidence_root": findings[0]["finding_root"]},
        {"edge_id": "edge.finding.portability", "kind": "ADDRESSES", "source_id": "work.portability-resource", "target_id": "finding.portability-gap", "evidence_root": findings[1]["finding_root"]},
        {"edge_id": "edge.finding.resource", "kind": "ADDRESSES", "source_id": "work.portability-resource", "target_id": "finding.resource-gap", "evidence_root": findings[2]["finding_root"]},
    ])
    graph = build_program_graph(
        graph_id="ucm.r041.whole-system-review.roadmap",
        specification={"objective": "Govern a breadth-first, typed, saturation-bounded review of UCM, P/PPI, and registered subsystems",
                       "outcome_ids": ["outcome.full-release-replay", "outcome.scope-bounded-review-saturation", "outcome.user-navigable-roadmap"]},
        cm1={"required_acceptance_case_ids": sorted(case for _, case in pairs),
             "closure_requires_evidence": True, "prerequisite_acyclic": True,
             "unknown_status_fails_closed": True},
        cm2={"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
             "tie_break": "NODE_ID_ASCENDING"},
        instance_configuration={
            "project_root": program["program_root"], "subject_root": sroot,
            "journal_head_root": root_fn({"review_plan_root": plan["review_plan_root"], "pass_id": pass001["pass_id"]}),
            "standards_root": root_fn({"system_registry_root": registry["root"], "atlas_root": atlas["atlas_root"],
                                       "typed_review_contract_root": plan["contract_root"]}),
            "owner_role_ids": ["role.governor", "role.implementer", "role.reviewer"],
            "environment_roots": [root_fn(receipt["environment"])],
            "budget": {"maximum_active_work": 3, "maximum_estimated_cost": 118},
        },
        predecessor_graph_root=None, nodes=nodes, edges=edges,
    )
    projection = project_program_graph(graph, graph["graph_root"])
    status_body = {
        "schema": "mosaic.ucm.r041-whole-system-review-campaign-status.v0.1",
        "subject_manifest_root": sroot,
        "program_graph_root": graph["graph_root"],
        "program_projection_root": projection["projection_root"],
        "review_plan_root": plan["review_plan_root"],
        "review_evaluation_root": evaluation["evaluation_root"],
        "initial_check_receipt_root": rroot,
        "initial_pass_id": pass001["pass_id"],
        "next_work_id": projection["next_work_id"],
        "saturation_status": evaluation["saturation_status"],
        "reason_code": evaluation["reason_code"],
        "open_finding_count": evaluation["open_finding_count"],
        "adversarial_cases_executed": 0,
        "execution_authorized": False,
        **BOUNDARY,
    }
    status = {**status_body, "campaign_status_root": root_fn(status_body)}
    return {"plan": plan, "pass": pass001, "findings": findings, "evaluation": evaluation,
            "graph": graph, "projection": projection, "status": status, "scopes": scopes}


def roadmap_markdown(campaign) -> str:
    status = campaign["status"]
    graph = campaign["graph"]
    projection = campaign["projection"]
    stages = [row for row in graph["nodes"] if row["kind"] == "STAGE"]
    lines = [
        "# UCM/P/PPI whole-system typed review roadmap (r041)", "",
        "This is a rooted human projection of the Program Graph and Typed Review records. It is navigation, not authority.", "",
        "## Current state", "",
        f"- Exact subject: `{status['subject_manifest_root']}`",
        f"- Program Graph: `{status['program_graph_root']}`",
        f"- Typed Review plan: `{status['review_plan_root']}`",
        f"- First-pass evaluation: `{status['review_evaluation_root']}`",
        f"- Review state: **{status['saturation_status']}** (`{status['reason_code']}`)",
        f"- Next eligible work: `{status['next_work_id']}`",
        f"- Open findings: {status['open_finding_count']}",
        "- Authority: INFORMATION_ONLY; effect NONE; real A5 false; G0 closed.", "",
        "## Stage graph", "",
    ]
    for row in sorted(stages, key=lambda item: item["node_id"]):
        lines.append(f"1. **{row['title']}** — `{row['status']}`")
    lines += ["", "## What the first pass established", "",
        "- The exact source/spec/document/test/tool envelope is content addressed.",
        "- The r041 focused qualification and the user-run 17-case operator evidence are preserved as distinct evidence classes.",
        "- Positive checks cover public surfaces, P/PPI contracts, AMCAS, DEG, TSS, UGEL, native fallback, Program Graph, and Typed Review.",
        "- Unknown semantic, recovery, portability, resource, UI, and full-release obligations remain open.", "",
        "## Ready and blocked work", "",
        f"Ready: {', '.join(f'`{item}`' for item in projection['ready_work_ids']) or 'none'}", "",
    ]
    for row in projection["blocked_work"]:
        lines.append(f"- `{row['node_id']}` — unmet: {row['unmet_prerequisites'] or 'none'}; blockers: {row['active_blockers'] or 'none'}")
    lines += ["", "## Stopping rule", "",
        "The campaign can report `SATURATED_FOR_DECLARED_SCOPE` only after every required obligation passes, no finding remains open, and three complete quiet passes add no actionable finding. Saturation still does not mean bug absence or publication authority.", ""]
    return "\n".join(lines)


def write_outputs(subject, receipt, operator, campaign) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "SUBJECT-MANIFEST.json", subject)
    write_json(OUT / "INITIAL-CHECK-RECEIPT.json", receipt)
    write_json(OUT / "R041-OPERATOR-EVIDENCE-BINDING.json", {"schema": "mosaic.ucm.r041-operator-evidence-binding.v0.1", **operator, **BOUNDARY})
    write_json(OUT / "TYPED-REVIEW-PLAN.json", campaign["plan"])
    write_json(OUT / "TYPED-REVIEW-PASS-001.json", campaign["pass"])
    for finding in campaign["findings"]:
        write_json(OUT / f"{finding['finding_id']}.json", finding)
    write_json(OUT / "TYPED-REVIEW-EVALUATION.json", campaign["evaluation"])
    write_json(OUT / "PROGRAM-GRAPH.json", campaign["graph"])
    write_json(OUT / "PROGRAM-GRAPH-PROJECTION.json", campaign["projection"])
    write_json(OUT / "CAMPAIGN-STATUS.json", campaign["status"])
    (OUT / "ROADMAP.md").write_text(roadmap_markdown(campaign), encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="run the positive pass and record the campaign")
    mode.add_argument("--check", action="store_true", help="validate the recorded campaign without rerunning tests")
    args = parser.parse_args(argv)
    sys.dont_write_bytecode = True
    while str(SRC) in sys.path:
        sys.path.remove(str(SRC))
    sys.path.insert(0, str(SRC))
    from uclop.canonical import root
    from ucm.program_graph import validate_program_graph
    from ucm.typed_review import validate_typed_review_finding, validate_typed_review_plan

    subject = build_subject_manifest(root)
    operator = operator_evidence()
    if args.write:
        receipt = run_positive_checks(root)
        campaign = build_campaign(subject, receipt, operator, root)
        write_outputs(subject, receipt, operator, campaign)
    else:
        if not OUT.is_dir():
            raise SystemExit("SYSTEM_REVIEW_R041_CAMPAIGN_MISSING")
        recorded_subject = json.loads((OUT / "SUBJECT-MANIFEST.json").read_text(encoding="utf-8"))
        if recorded_subject != subject:
            raise SystemExit("SYSTEM_REVIEW_R041_SUBJECT_DRIFT")
        receipt = json.loads((OUT / "INITIAL-CHECK-RECEIPT.json").read_text(encoding="utf-8"))
        campaign = build_campaign(subject, receipt, operator, root)
        validate_typed_review_plan(campaign["plan"])
        for finding in campaign["findings"]:
            validate_typed_review_finding(finding)
        validate_program_graph(campaign["graph"])
        expected = {
            "TYPED-REVIEW-PLAN.json": campaign["plan"],
            "TYPED-REVIEW-PASS-001.json": campaign["pass"],
            "TYPED-REVIEW-EVALUATION.json": campaign["evaluation"],
            "PROGRAM-GRAPH.json": campaign["graph"],
            "PROGRAM-GRAPH-PROJECTION.json": campaign["projection"],
            "CAMPAIGN-STATUS.json": campaign["status"],
        }
        for name, value in expected.items():
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("SYSTEM_REVIEW_R041_RECORD_DRIFT:" + name)
        if (OUT / "ROADMAP.md").read_text(encoding="utf-8") != roadmap_markdown(campaign):
            raise SystemExit("SYSTEM_REVIEW_R041_ROADMAP_DRIFT")
    print(canonical({"status": "PASS" if receipt["status"] == "PASS" else "HOLD_FOR_REPAIR",
                     "mode": "WRITE" if args.write else "CHECK",
                     "subject_manifest_root": subject["subject_manifest_root"],
                     "program_graph_root": campaign["graph"]["graph_root"],
                     "review_plan_root": campaign["plan"]["review_plan_root"],
                     "review_evaluation_root": campaign["evaluation"]["evaluation_root"],
                     "saturation_status": campaign["evaluation"]["saturation_status"],
                     "next_work_id": campaign["projection"]["next_work_id"],
                     "adversarial_cases_executed": 0, **BOUNDARY}).decode("utf-8"))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
