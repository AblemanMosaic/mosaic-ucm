#!/usr/bin/env python3
"""Build the post-qualification r042 Program Graph and Typed Review campaign."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
sys.path.insert(0, str(ROOT / "src"))

from uclop.canonical import canonical_bytes, root  # noqa: E402
from ucm.program_graph import build_program_graph, project_program_graph  # noqa: E402
from ucm.review_evidence import build_review_evidence_catalog  # noqa: E402
from ucm.typed_review import build_typed_review_plan, evaluate_typed_review  # noqa: E402


def write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def node(node_id: str, kind: str, title: str, status: str, *, evidence=(),
         predicate=None, check=None, priority=50, risk=50, unblock=50, cost=5,
         reasons=()) -> dict:
    return {"node_id": node_id, "kind": kind, "title": title, "status": status,
            "acceptance_predicate_id": predicate, "direct_check_id": check,
            "evidence_roots": sorted(evidence), "priority": priority,
            "risk_reduction": risk, "unblock_value": unblock,
            "estimated_cost": cost, "reason_codes": sorted(reasons)}


def build(qualification: dict) -> dict[str, dict]:
    program = json.loads((ROOT / "program/evidence-closure-r042/PROGRAM.json").read_text(encoding="utf-8"))
    subject = qualification["source_manifest_root"]
    checks = program["direct_closure_check_ids"]
    if qualification.get("status") != "PASS" or any(check not in qualification.get("test_ids", []) for check in checks):
        raise SystemExit("R042_QUALIFICATION_CHECK_DENOMINATOR_MISMATCH")
    catalog = build_review_evidence_catalog(subject_root=subject,
        sources=[{"source_kind": "PUBLIC_QUALIFICATION", "record": qualification}])
    obligations = []
    for index, check in enumerate(checks, 1):
        obligations.append({"obligation_id": f"r042.acceptance.{index:02d}",
            "criterion_id": f"ECR042-{index:02d}",
            "predicate_id": f"predicate.r042.acceptance.{index:02d}",
            "direct_check_ids": [check], "minimum_independence": "BUILDER",
            "required_method": "TEST", "required_depth": "COMPREHENSIVE",
            "required_coverage": "EXHAUSTIVE_DECLARED_DENOMINATOR",
            "expected_status": "PASS"})
    plan = build_typed_review_plan(
        review_id="ucm.r042.evidence-closure",
        specification={"objective": "Close the r041 evidence and packaging findings on the exact r042 source",
                       "subject_class": "UCM_R042_SUCCESSOR"},
        cm1={"required_lane_ids": ["EVIDENCE_CUSTODY", "PACKAGING_RELEASE"],
             "required_obligation_ids": [row["obligation_id"] for row in obligations],
             "closure_requires_direct_predicate": True, "counterevidence_preserved": True,
             "unknown_fails_closed": True},
        cm2={"lane_order": ["EVIDENCE_CUSTODY", "PACKAGING_RELEASE"],
             "quiet_pass_window": 1,
             "severity_order": ["CRITICAL", "HIGH", "MED", "LOW", "INFO"]},
        instance_configuration={"subject_root": subject,
             "artifact_roots": [qualification["release_root"], qualification["runtime_sha256"]],
             "scope_roots": [program["program_root"]],
             "reviewer_role_roots": [root("R042_BUILDER_QUALIFICATION_ROLE")],
             "environment_roots": [root(qualification["python"])],
             "tool_roots": [root("PUBLIC_RELEASE_QUALIFIER")],
             "budget": {"maximum_passes": 2, "maximum_observations": len(obligations) * 2}},
        predecessor_review_root=None,
        lanes=[
            {"lane_id": "EVIDENCE_CUSTODY", "applicability": "APPLICABLE",
             "objective": "Resolve exact test and receipt referents",
             "obligations": obligations[:5]},
            {"lane_id": "PACKAGING_RELEASE", "applicability": "APPLICABLE",
             "objective": "Prove source-pure release and operator boundaries",
             "obligations": obligations[5:]},
        ])
    pass_record = {"pass_id": "r042.builder-qualification-pass",
        "plan_root": plan["review_plan_root"], "subject_root": subject,
        "reviewer_root": root("R042_BUILDER_QUALIFICATION_ROLE"),
        "independence": "BUILDER", "new_actionable_finding_count": 0,
        "observations": [{"obligation_id": obligation["obligation_id"],
            "predicate_id": obligation["predicate_id"], "check_id": obligation["direct_check_ids"][0],
            "status": "PASS", "evidence_roots": [qualification["root"]],
            "counterevidence_roots": [], "notes": "Resolved from exact public qualification receipt."}
            for obligation in obligations]}
    evaluation = evaluate_typed_review(plan=plan, expected_plan_root=plan["review_plan_root"],
        passes=[pass_record], findings=[], evidence_catalog=catalog,
        expected_evidence_catalog_root=catalog["catalog_root"])
    nodes = [
        node("goal.r042", "GOAL", "Close r041 evidence and packaging findings", "ACTIVE",
             evidence=[qualification["root"]], priority=100, risk=100, unblock=100),
        node("stage.builder", "STAGE", "Builder qualification", "CLOSED",
             evidence=[qualification["root"]], priority=100, risk=90, unblock=100),
        node("stage.operator", "STAGE", "User-run operator court", "READY",
             priority=100, risk=100, unblock=100, reasons=["USER_RUN_REQUIRED"]),
    ]
    edges = [{"edge_id": "edge.goal.builder", "kind": "REFINES_AND",
              "source_id": "goal.r042", "target_id": "stage.builder", "evidence_root": None},
             {"edge_id": "edge.goal.operator", "kind": "REFINES_AND",
              "source_id": "goal.r042", "target_id": "stage.operator", "evidence_root": None}]
    for index, check in enumerate(checks, 1):
        case = f"case.r042.{index:02d}"; work = f"work.r042.{index:02d}"
        nodes.append(node(case, "ACCEPTANCE_CASE", f"ECR042-{index:02d}", "CLOSED",
            evidence=[qualification["root"]], predicate=f"predicate.r042.acceptance.{index:02d}",
            check=check, priority=90, risk=90, unblock=90, reasons=["BUILDER_QUALIFICATION_PASS"]))
        nodes.append(node(work, "WORK_UNIT", f"Implement ECR042-{index:02d}", "CLOSED",
            evidence=[qualification["root"]], priority=90, risk=90, unblock=90))
        edges.append({"edge_id": f"edge.work.{index:02d}", "kind": "ADDRESSES",
                      "source_id": work, "target_id": case, "evidence_root": qualification["root"]})
    graph = build_program_graph(
        graph_id="ucm.r042.evidence-closure.roadmap",
        specification={"objective": "Close r041 and prepare an exact operator subject",
                       "outcome_ids": ["outcome.builder-qualified", "outcome.operator-reviewed"]},
        cm1={"required_acceptance_case_ids": [f"case.r042.{index:02d}" for index in range(1, len(checks) + 1)],
             "closure_requires_evidence": True, "prerequisite_acyclic": True,
             "unknown_status_fails_closed": True},
        cm2={"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
             "tie_break": "NODE_ID_ASCENDING"},
        instance_configuration={"project_root": program["program_root"], "subject_root": subject,
             "journal_head_root": evaluation["evaluation_root"],
             "standards_root": root({"program_contract": "v0.2", "review_contract": "v0.2"}),
             "owner_role_ids": ["role.governor", "role.implementer", "role.operator"],
             "environment_roots": [root(qualification["python"])],
             "budget": {"maximum_active_work": 1, "maximum_estimated_cost": 1},
             "review_evidence_catalog": catalog},
        predecessor_graph_root=None, nodes=nodes, edges=edges)
    projection = project_program_graph(graph, graph["graph_root"])
    status_body = {"schema": "mosaic.ucm.r042-evidence-closure-status.v0.1",
        "subject_root": subject, "qualification_root": qualification["root"],
        "program_root": program["program_root"], "review_evidence_catalog_root": catalog["catalog_root"],
        "review_plan_root": plan["review_plan_root"], "review_evaluation_root": evaluation["evaluation_root"],
        "program_graph_root": graph["graph_root"], "program_projection_root": projection["projection_root"],
        "saturation_status": evaluation["saturation_status"], "assurance_level": evaluation["assurance_level"],
        "next_work_id": "stage.operator", "operator_tier1_status": "USER_RUN_REQUIRED",
        "independent_review_status": "NOT_PERFORMED", "execution_authorized": False, **BOUNDARY}
    status = {**status_body, "campaign_status_root": root(status_body)}
    return {"REVIEW-EVIDENCE-CATALOG.json": catalog, "TYPED-REVIEW-PLAN-SUCCESSOR-001.json": plan,
            "TYPED-REVIEW-PASS-001.json": pass_record,
            "TYPED-REVIEW-EVALUATION-SUCCESSOR-001.json": evaluation,
            "PROGRAM-GRAPH-SUCCESSOR-001.json": graph,
            "PROGRAM-GRAPH-PROJECTION-SUCCESSOR-001.json": projection,
            "CAMPAIGN-FINAL-STATUS.json": status}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualification", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "evidence" / "evidence-closure-r042")
    args = parser.parse_args()
    qualification = json.loads(args.qualification.read_text(encoding="utf-8"))
    payload = build(qualification)
    args.output.mkdir(parents=True, exist_ok=True)
    for old in args.output.glob("*.json"):
        old.unlink()
    for name, value in sorted(payload.items()):
        write(args.output / name, value)
    print(json.dumps({"status": "PASS", "output": str(args.output),
        "campaign_status_root": payload["CAMPAIGN-FINAL-STATUS.json"]["campaign_status_root"],
        "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
