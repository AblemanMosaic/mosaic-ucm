"""Build the exact r039-r040 Program Graph and Typed Review demonstration."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
while str(SRC) in sys.path:
    sys.path.remove(str(SRC))
sys.path.insert(0, str(SRC))

from uclop.canonical import canonical_bytes, root, strict_loads
from ucm.program_graph import build_program_graph, program_graph_contract, project_program_graph
from ucm.typed_review import (build_typed_review_finding, build_typed_review_plan,
                              evaluate_typed_review, typed_review_contract)


REVIEW = ROOT / "review" / "r039-r040-typed-demo"
OUT = ROOT / "examples" / "program-review-r041"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def obligation(obligation_id, criterion_id, predicate_id, method, depth="FOCUSED", coverage="REPRESENTATIVE"):
    return {"obligation_id": obligation_id, "criterion_id": criterion_id,
            "predicate_id": predicate_id, "required_method": method,
            "required_depth": depth, "required_coverage": coverage,
            "expected_status": "PASS"}


def lane(lane_id, objective, obligations):
    return {"lane_id": lane_id, "applicability": "APPLICABLE",
            "objective": objective, "obligations": obligations}


def review_plan(revision, subject_root, artifact_roots, obligations_by_lane, predecessor=None):
    lane_order = list(obligations_by_lane)
    required = sorted(row["obligation_id"] for rows in obligations_by_lane.values() for row in rows)
    return build_typed_review_plan(
        review_id=f"ucm.tss.{revision}.typed-review",
        specification={"objective": f"Review the exact UCM TSS {revision} subject through declared lanes",
                       "subject_class": "UCM_TSS_SUCCESSOR"},
        cm1={"required_lane_ids": sorted(lane_order), "required_obligation_ids": required,
             "closure_requires_direct_predicate": True, "counterevidence_preserved": True,
             "unknown_fails_closed": True},
        cm2={"lane_order": lane_order, "quiet_pass_window": 2,
             "severity_order": ["CRITICAL", "HIGH", "MED", "LOW", "INFO"]},
        instance_configuration={"subject_root": subject_root, "artifact_roots": sorted(artifact_roots),
            "scope_roots": [root({"revision": revision, "scope": "CARRIED_REVIEW_SUBJECT"})],
            "reviewer_role_roots": [root("INDEPENDENT_PASSIVE_REVIEWER_ROLE")],
            "environment_roots": [root("REVIEW_ENVIRONMENT_REPORTED_IN_CARRIED_RETURN")],
            "tool_roots": [root("STDLIB_READ_ONLY_REVIEW_TOOLCHAIN")],
            "budget": {"maximum_passes": 4, "maximum_observations": 64}},
        predecessor_review_root=predecessor, lanes=[lane(key, key.replace("_", " ").title(), value)
                                                    for key, value in obligations_by_lane.items()])


def observation(obligation_id, predicate_id, check_id, status, evidence_root, notes):
    return {"obligation_id": obligation_id, "predicate_id": predicate_id, "check_id": check_id,
            "status": status, "evidence_roots": [evidence_root], "counterevidence_roots": [],
            "notes": notes}


def finding(plan, finding_id, obligation_id, severity, summary, evidence_root):
    return build_typed_review_finding(
        finding_id=finding_id, plan_root=plan["review_plan_root"],
        subject_root=plan["instance_configuration"]["subject_root"], obligation_id=obligation_id,
        severity=severity, status="OPEN", summary=summary, evidence_roots=[evidence_root],
        counterevidence_roots=[])


def node(node_id, kind, title, status, evidence=(), predicate=None, check=None,
         priority=50, risk=50, unblock=50, cost=10, reasons=()):
    return {"node_id": node_id, "kind": kind, "title": title, "status": status,
            "acceptance_predicate_id": predicate, "direct_check_id": check,
            "evidence_roots": sorted(evidence), "priority": priority, "risk_reduction": risk,
            "unblock_value": unblock, "estimated_cost": cost, "reason_codes": sorted(reasons)}


def build() -> dict:
    r039_findings_path = REVIEW / "R039-FINDINGS.json"
    r039_report_path = REVIEW / "R039-REPORT.md"
    r040_findings_path = REVIEW / "R040-FINDINGS.json"
    r040_report_path = REVIEW / "R040-REPORT.md"
    required = [r039_findings_path, r039_report_path, r040_findings_path, r040_report_path]
    if not all(path.is_file() for path in required):
        raise SystemExit("REVIEW_INPUT_MISSING")
    r039 = strict_loads(r039_findings_path.read_bytes())
    r040 = strict_loads(r040_findings_path.read_bytes())
    r039_subject = r039["identity_observed"]["handoff_root"]
    r040_subject = r040["identity_observed"]["transport_root"]
    r039_evidence = sha(r039_findings_path); r040_evidence = sha(r040_findings_path)
    r039_artifacts = [r039_evidence, sha(r039_report_path)]
    r040_artifacts = [r040_evidence, sha(r040_report_path)]

    r039_obligations = {
        "SEMANTIC_CORRECTNESS": [
            obligation("r039.matrix", "TSS.I01-I15", "predicate.matrix-cells-derived-per-invariant", "ANALYZE", "COMPREHENSIVE", "EXHAUSTIVE_DECLARED_DENOMINATOR"),
            obligation("r039.snapshot", "TSS.I12", "predicate.snapshot-derived-from-history", "ANALYZE")],
        "EVIDENCE_CUSTODY": [
            obligation("r039.handoff", "R039.HANDOFF", "predicate.qualification-replayable-from-handoff", "INSPECT")],
    }
    plan039 = review_plan("r039", r039_subject, r039_artifacts, r039_obligations)
    findings039 = [
        finding(plan039, "R39-01", "r039.matrix", "MED", "The 45-cell matrix was counted rather than checked cell by cell.", r039_evidence),
        finding(plan039, "R39-02", "r039.snapshot", "MED", "Archive reconstruction trusted a resealed base snapshot.", r039_evidence),
        finding(plan039, "R39-03", "r039.handoff", "LOW", "The focused handoff could not replay its declared qualification.", r039_evidence),
    ]
    pass039 = {"pass_id": "r039.passive-review", "plan_root": plan039["review_plan_root"],
        "subject_root": r039_subject, "reviewer_root": root("R039_INDEPENDENT_REVIEWER"),
        "independence": "INDEPENDENT", "new_actionable_finding_count": 3,
        "observations": [
            observation("r039.matrix", "predicate.matrix-cells-derived-per-invariant", "review.r039.matrix-source-analysis", "FAIL", r039_evidence, "Coverage was asserted by multiplication rather than derived per cell."),
            observation("r039.snapshot", "predicate.snapshot-derived-from-history", "review.r039.snapshot-source-analysis", "FAIL", r039_evidence, "The base snapshot was self-consistent but not re-derived."),
            observation("r039.handoff", "predicate.qualification-replayable-from-handoff", "review.r039.handoff-inventory", "FAIL", r039_evidence, "Tests and builders needed for replay were absent."),
        ]}
    evaluation039 = evaluate_typed_review(plan=plan039, expected_plan_root=plan039["review_plan_root"],
                                          passes=[pass039], findings=findings039)

    r040_obligations = {
        "HAPPY_PATH": [
            obligation("r040.snapshot-repair", "R39-02", "predicate.resealed-snapshot-refused", "TEST"),
            obligation("r040.focused-replay", "R39-03", "predicate.focused-qualification-replayable", "REPLAY")],
        "SEMANTIC_CORRECTNESS": [
            obligation("r040.matrix-directness", "R40-01", "predicate.each-pass-cell-has-invariant-specific-check", "ANALYZE", "COMPREHENSIVE", "EXHAUSTIVE_DECLARED_DENOMINATOR")],
        "PACKAGING_RELEASE": [
            obligation("r040.release-custody", "R40-02", "predicate.claimed-release-qualification-carried", "INSPECT")],
        "EVIDENCE_CUSTODY": [
            obligation("r040.closure-resolution", "R40-03", "predicate.closure-id-resolves-to-receipt-check", "RECOMPUTE")],
    }
    plan040 = review_plan("r040", r040_subject, r040_artifacts, r040_obligations,
                          predecessor=plan039["review_plan_root"])
    findings040 = [
        finding(plan040, "R40-01", "r040.matrix-directness", "LOW", "Several PASS cells cited proxy checks for different invariants.", r040_evidence),
        finding(plan040, "R40-02", "r040.release-custody", "LOW", "The focused transport omitted the release qualification its identity named.", r040_evidence),
        finding(plan040, "R40-03", "r040.closure-resolution", "LOW", "Symbolic closure ids resolved to no receipt test or court case.", r040_evidence),
    ]
    pass040 = {"pass_id": "r040.passive-review", "plan_root": plan040["review_plan_root"],
        "subject_root": r040_subject, "reviewer_root": root("R040_INDEPENDENT_REVIEWER"),
        "independence": "INDEPENDENT", "new_actionable_finding_count": 3,
        "observations": [
            observation("r040.snapshot-repair", "predicate.resealed-snapshot-refused", "test_archive_base_suffix_correction_and_horizon", "PASS", r040_evidence, "The repaired implementation re-derived and compared the base projection."),
            observation("r040.focused-replay", "predicate.focused-qualification-replayable", "review.r040.focused-replay", "PASS", r040_evidence, "The carried focused qualification replayed on the review host."),
            observation("r040.matrix-directness", "predicate.each-pass-cell-has-invariant-specific-check", "review.r040.matrix-cell-analysis", "FAIL", r040_evidence, "PASS cells still reused proxy keys across distinct invariants."),
            observation("r040.release-custody", "predicate.claimed-release-qualification-carried", "review.r040.transport-inventory", "FAIL", r040_evidence, "The claimed release receipt and archives were not carried."),
            observation("r040.closure-resolution", "predicate.closure-id-resolves-to-receipt-check", "review.r040.closure-id-resolution", "FAIL", r040_evidence, "R040.* closure ids matched no executable check."),
        ]}
    evaluation040 = evaluate_typed_review(plan=plan040, expected_plan_root=plan040["review_plan_root"],
                                          passes=[pass040], findings=findings040)

    acceptance_evidence = {
        "case.r039.matrix": root({"finding": "R39-01", "closed_in": "r040", "residual": "R40-01"}),
        "case.r039.snapshot": root({"finding": "R39-02", "closed_in": "r040"}),
        "case.r039.handoff": root({"finding": "R39-03", "closed_for": "FOCUSED_QUALIFICATION"}),
    }
    nodes = [
        node("goal.tss", "GOAL", "Make TSS review-complete and release-replayable", "ACTIVE", priority=100, risk=100, unblock=100),
        node("stage.r039", "STAGE", "r039 TSS candidate", "SUPERSEDED", [r039_evidence], reasons=["HOLD_FOR_REPAIR"]),
        node("stage.r040", "STAGE", "r040 focused successor", "ACTIVE", [r040_evidence], reasons=["INCOMPLETE_REVIEW"]),
        node("case.r039.matrix", "ACCEPTANCE_CASE", "Replace counted coverage with per-cell records", "CLOSED",
             [acceptance_evidence["case.r039.matrix"]], "predicate.matrix-records-cell-specific", "test_matrix_records_are_rooted_and_denominator_complete", reasons=["R39_01_CLOSED_WITH_RESIDUAL"]),
        node("case.r039.snapshot", "ACCEPTANCE_CASE", "Re-derive base snapshot from history", "CLOSED",
             [acceptance_evidence["case.r039.snapshot"]], "predicate.resealed-snapshot-refused", "test_archive_base_suffix_correction_and_horizon", reasons=["R39_02_CLOSED"]),
        node("case.r039.handoff", "ACCEPTANCE_CASE", "Carry focused qualification inputs", "CLOSED",
             [acceptance_evidence["case.r039.handoff"]], "predicate.focused-qualification-replayable", "review.r040.focused-replay", reasons=["R39_03_FOCUSED_CLOSURE"]),
        node("case.r040.proxy", "ACCEPTANCE_CASE", "Bind every PASS cell to its invariant-specific predicate", "PLANNED", priority=95, risk=95, unblock=80),
        node("case.r040.release", "ACCEPTANCE_CASE", "Carry or narrow the claimed release qualification", "PLANNED", priority=85, risk=75, unblock=90),
        node("case.r040.closure", "ACCEPTANCE_CASE", "Resolve every closure id to a receipt check", "PLANNED", priority=90, risk=85, unblock=85),
        node("work.r041.proxy", "WORK_UNIT", "Implement criterion-specific typed review predicates", "READY", priority=95, risk=95, unblock=80, cost=13),
        node("work.r041.release", "WORK_UNIT", "Prepare an exact self-contained successor handoff", "READY", priority=85, risk=75, unblock=90, cost=21),
        node("work.r041.closure", "WORK_UNIT", "Bind program acceptance cases to real tests and court cases", "READY", priority=90, risk=85, unblock=85, cost=8),
    ]
    edges = [
        {"edge_id": "edge.goal.r040", "kind": "REFINES_AND", "source_id": "goal.tss", "target_id": "stage.r040", "evidence_root": None},
        {"edge_id": "edge.r039.r040", "kind": "SUPERSEDES", "source_id": "stage.r040", "target_id": "stage.r039", "evidence_root": r040_evidence},
        *[{"edge_id": f"edge.goal.{case.split('.')[-1]}", "kind": "REFINES_AND", "source_id": "goal.tss", "target_id": case, "evidence_root": None}
          for case in ("case.r040.proxy", "case.r040.release", "case.r040.closure")],
        {"edge_id": "edge.work.proxy", "kind": "ADDRESSES", "source_id": "work.r041.proxy", "target_id": "case.r040.proxy", "evidence_root": r040_evidence},
        {"edge_id": "edge.work.release", "kind": "ADDRESSES", "source_id": "work.r041.release", "target_id": "case.r040.release", "evidence_root": r040_evidence},
        {"edge_id": "edge.work.closure", "kind": "ADDRESSES", "source_id": "work.r041.closure", "target_id": "case.r040.closure", "evidence_root": r040_evidence},
    ]
    graph = build_program_graph(
        graph_id="ucm.tss.r039-r041.program",
        specification={"objective": "Carry the r039-r040 TSS findings into an exact r041 closure program",
                       "outcome_ids": ["outcome.exact-successor", "outcome.review-saturation"]},
        cm1={"required_acceptance_case_ids": ["case.r039.handoff", "case.r039.matrix", "case.r039.snapshot",
                                               "case.r040.closure", "case.r040.proxy", "case.r040.release"],
             "closure_requires_evidence": True, "prerequisite_acyclic": True,
             "unknown_status_fails_closed": True},
        cm2={"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
             "tie_break": "NODE_ID_ASCENDING"},
        instance_configuration={"project_root": root("UCM_V0.1_R041_PROJECT"), "subject_root": r040_subject,
             "journal_head_root": root({"r039_evaluation": evaluation039["evaluation_root"],
                                        "r040_evaluation": evaluation040["evaluation_root"]}),
             "standards_root": root({"program": program_graph_contract()["contract_root"],
                                     "review": typed_review_contract()["contract_root"]}),
             "owner_role_ids": ["role.governor", "role.implementer", "role.reviewer"],
             "environment_roots": [root("WINDOWS_BUILDER_ENVIRONMENT")],
             "budget": {"maximum_active_work": 3, "maximum_estimated_cost": 42}},
        predecessor_graph_root=None, nodes=nodes, edges=edges)
    projection = project_program_graph(graph, graph["graph_root"])
    manifest = {
        "schema": "mosaic.ucm.program-review-r041-demonstration.v0.1",
        "source_artifacts": [{"path": path.relative_to(ROOT).as_posix(), "sha256": sha(path)} for path in required],
        "r039": {"plan_root": plan039["review_plan_root"], "evaluation_root": evaluation039["evaluation_root"],
                 "saturation_status": evaluation039["saturation_status"]},
        "r040": {"plan_root": plan040["review_plan_root"], "evaluation_root": evaluation040["evaluation_root"],
                 "saturation_status": evaluation040["saturation_status"]},
        "program_graph_root": graph["graph_root"], "projection_root": projection["projection_root"],
        "next_work_id": projection["next_work_id"],
        "finding_count": len(findings039) + len(findings040),
        "standing": "INFORMATION_ONLY", "authority_effect": "NONE", "real_a5": False, "g0": "CLOSED",
    }
    manifest["demonstration_root"] = root(manifest)
    outputs = {
        "PROGRAM-GRAPH-CONTRACT.json": program_graph_contract(),
        "TYPED-REVIEW-CONTRACT.json": typed_review_contract(),
        "R039-TYPED-REVIEW-PLAN.json": plan039,
        "R039-TYPED-REVIEW-EVALUATION.json": evaluation039,
        "R040-TYPED-REVIEW-PLAN.json": plan040,
        "R040-TYPED-REVIEW-EVALUATION.json": evaluation040,
        "PROGRAM-GRAPH.json": graph,
        "PROGRAM-GRAPH-PROJECTION.json": projection,
        "DEMONSTRATION.json": manifest,
    }
    for name, value in outputs.items(): write(OUT / name, value)
    write(ROOT / "spec" / "PIPPI-PROGRAM-GRAPH-CONTRACT.json", program_graph_contract())
    write(ROOT / "spec" / "PIPPI-TYPED-REVIEW-PROGRAM-CONTRACT.json", typed_review_contract())
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    before = {path.name: path.read_bytes() for path in OUT.glob("*.json")} if OUT.is_dir() else {}
    result = build()
    if args.check:
        after = {path.name: path.read_bytes() for path in OUT.glob("*.json")}
        if before != after: raise SystemExit("PROGRAM_REVIEW_R041_GENERATED_OUTPUT_DRIFT")
    print(canonical_bytes(result).decode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
