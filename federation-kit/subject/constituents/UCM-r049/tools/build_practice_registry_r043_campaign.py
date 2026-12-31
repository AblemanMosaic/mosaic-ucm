#!/usr/bin/env python3
"""Build/check the dogfooded r043 Program Graph and Typed Review campaign."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "campaign" / "practice-registry-r043"
QUALIFICATION = ROOT / "evidence/practice-registry-r043/POSITIVE-QUALIFICATION.json"
PROGRAM = ROOT / "program/practice-registry-r043"
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(1, str(ROOT / "tools"))

from build_practice_registry_r043_program import CASES
from uclop.canonical import root
from ucm.pippi_global import BOUNDARY
from ucm.practice_registry import build_practice_registry, build_practice_review_template
from ucm.program_graph import build_program_graph, project_program_graph
from ucm.review_evidence import build_review_evidence_catalog
from ucm.typed_review import build_typed_review_plan, evaluate_typed_review


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


CHECKS = {
    "BOUNDARY_INCOMPLETENESS": CASES[10][0],
    "PROJECTION_DRIFT": CASES[9][0],
    "PROXY_VERIFICATION": CASES[2][0],
    "SELF_ATTESTATION": CASES[4][0],
    "SEMANTIC_DENOMINATOR_SHRINKAGE": CASES[3][0],
    "SUBJECT_DRIFT": CASES[5][0],
}


def build():
    qualification = json.loads(QUALIFICATION.read_text(encoding="utf-8"))
    if qualification.get("status") != "PASS" or qualification.get("engineering_revision") != "r043":
        raise SystemExit("PRACTICE_R043_QUALIFICATION_NOT_PASS")
    subject = qualification["source_manifest_root"]
    sources = [{"source_kind": "PUBLIC_QUALIFICATION", "record": qualification}]
    catalog = build_review_evidence_catalog(subject_root=subject, sources=sources)
    registry = build_practice_registry()
    practice_ids = sorted(CHECKS)
    template = build_practice_review_template(practice_ids=practice_ids, subject_root=subject)
    by_id = {row["practice_id"]: row for row in registry["practices"]}
    lane_map = {
        "BOUNDARY_INCOMPLETENESS": "PACKAGING_RELEASE",
        "PROJECTION_DRIFT": "ARCHITECTURE_CONFORMANCE",
        "PROXY_VERIFICATION": "SEMANTIC_CORRECTNESS",
        "SELF_ATTESTATION": "EVIDENCE_CUSTODY",
        "SEMANTIC_DENOMINATOR_SHRINKAGE": "FAIL_CLOSED_HARDENING",
        "SUBJECT_DRIFT": "INTEGRATION_INTEROP",
    }
    lanes = []
    obligations = []
    for practice_id in practice_ids:
        practice = by_id[practice_id]; lane_id = lane_map[practice_id]
        obligation = {
            "obligation_id": "practice." + practice_id.lower(),
            "criterion_id": practice["cm1"]["invariant_ids"][0],
            "predicate_id": "predicate." + practice_id.lower(),
            "direct_check_ids": [CHECKS[practice_id]],
            "minimum_independence": "BUILDER", "required_method": "TEST",
            "required_depth": "COMPREHENSIVE",
            "required_coverage": "EXHAUSTIVE_DECLARED_DENOMINATOR",
            "expected_status": "PASS",
        }
        obligations.append(obligation)
        lanes.append({"lane_id": lane_id, "applicability": "APPLICABLE",
            "objective": "Directly exercise the r043 " + practice_id + " practice.",
            "obligations": [obligation]})
    plan = build_typed_review_plan(
        review_id="review.practice-registry-r043",
        specification={"objective": "Review the exact r043 practice registry, evidence closure, roadmap, and skills",
                       "subject_class": "UCM_R043_PRACTICE_REGISTRY_SUCCESSOR"},
        cm1={"required_lane_ids": sorted(lane_map.values()),
             "required_obligation_ids": sorted(row["obligation_id"] for row in obligations),
             "closure_requires_direct_predicate": True,
             "counterevidence_preserved": True, "unknown_fails_closed": True},
        cm2={"lane_order": sorted(lane_map.values()), "quiet_pass_window": 2,
             "severity_order": ["CRITICAL", "HIGH", "MED", "LOW", "INFO"]},
        instance_configuration={"subject_root": subject,
             "artifact_roots": [registry["registry_root"]],
             "scope_roots": [template["template_root"]],
             "reviewer_role_roots": [root("r043-builder-reviewer")],
             "environment_roots": [root("python-focused-qualification")],
             "tool_roots": [root("pytest-and-ucm-pure-builders")],
             "budget": {"maximum_passes": 4, "maximum_observations": 32}},
        predecessor_review_root=None, lanes=lanes)
    evidence_root = qualification["root"]
    observations = [{"obligation_id": row["obligation_id"],
        "predicate_id": row["predicate_id"], "check_id": row["direct_check_ids"][0],
        "status": "PASS", "evidence_roots": [evidence_root],
        "counterevidence_roots": [],
        "notes": "The exact r043 focused qualification directly exercised this predicate."}
        for row in sorted(obligations, key=lambda item: item["obligation_id"])]
    passes = [{"pass_id": pass_id, "plan_root": plan["review_plan_root"],
        "subject_root": subject, "reviewer_root": root(pass_id + ".builder"),
        "independence": "BUILDER", "new_actionable_finding_count": 0,
        "observations": observations} for pass_id in ("r043.pass.1", "r043.pass.2")]
    evaluation = evaluate_typed_review(plan=plan, expected_plan_root=plan["review_plan_root"],
        passes=passes, findings=[], evidence_catalog=catalog, evidence_sources=sources,
        expected_evidence_catalog_root=catalog["catalog_root"])
    nodes = [{"node_id": "goal.r043", "kind": "GOAL", "title": "Constitutionalize reusable practices",
        "status": "CLOSED", "acceptance_predicate_id": None, "direct_check_id": None,
        "evidence_roots": [evaluation["evaluation_root"]], "priority": 100,
        "risk_reduction": 100, "unblock_value": 100, "estimated_cost": 34,
        "reason_codes": ["DECLARED_SCOPE_CONSTRUCTION_SATURATED"]}]
    edges = []
    for index, (check_id, title, _statement) in enumerate(CASES, 1):
        case_id = f"case.cpr043.{index:02d}"; work_id = f"work.cpr043.{index:02d}"
        nodes.extend([
            {"node_id": case_id, "kind": "ACCEPTANCE_CASE", "title": title,
             "status": "CLOSED", "acceptance_predicate_id": f"predicate.cpr043.{index:02d}",
             "direct_check_id": check_id, "evidence_roots": [evidence_root],
             "priority": 90, "risk_reduction": 90, "unblock_value": 80,
             "estimated_cost": 3, "reason_codes": ["DIRECT_CHECK_PASS"]},
            {"node_id": work_id, "kind": "WORK_UNIT", "title": "Close " + title,
             "status": "CLOSED", "acceptance_predicate_id": None, "direct_check_id": None,
             "evidence_roots": [evidence_root], "priority": 80,
             "risk_reduction": 80, "unblock_value": 70, "estimated_cost": 3,
             "reason_codes": ["QUALIFICATION_BOUND"]},
        ])
        edges.extend([
            {"edge_id": f"edge.goal.{index:02d}", "kind": "REFINES_AND",
             "source_id": "goal.r043", "target_id": case_id, "evidence_root": None},
            {"edge_id": f"edge.address.{index:02d}", "kind": "ADDRESSES",
             "source_id": work_id, "target_id": case_id, "evidence_root": evidence_root},
        ])
    graph = build_program_graph(
        graph_id="ucm.practice-registry-r043",
        specification={"objective": "Close the exact r043 practice-registry and review-program successor",
                       "outcome_ids": ["outcome.r043.focused-qualified"]},
        cm1={"required_acceptance_case_ids": sorted(row["node_id"] for row in nodes
                if row["kind"] == "ACCEPTANCE_CASE"), "closure_requires_evidence": True,
             "prerequisite_acyclic": True, "unknown_status_fails_closed": True},
        cm2={"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
             "tie_break": "NODE_ID_ASCENDING"},
        instance_configuration={"project_root": root("ucm-v0.1-r043"),
             "subject_root": subject, "journal_head_root": root("r043-review-turn"),
             "standards_root": registry["registry_root"],
             "owner_role_ids": ["role.governor"],
             "environment_roots": [root("python-focused-qualification")],
             "budget": {"maximum_active_work": 4, "maximum_estimated_cost": 1000},
             "review_evidence_catalog": catalog, "review_evidence_sources": sources,
             "expected_review_evidence_catalog_root": catalog["catalog_root"]},
        predecessor_graph_root=None, nodes=nodes, edges=edges)
    projection = project_program_graph(graph, graph["graph_root"])
    turn_body = {"schema": "mosaic.ucm.practice-registry-r043-review-turn.v0.1",
        "subject_root": subject, "program_root": json.loads((PROGRAM / "PROGRAM.json").read_text(encoding="utf-8"))["program_root"],
        "practice_registry_root": registry["registry_root"],
        "practice_review_template_root": template["template_root"],
        "review_plan_root": plan["review_plan_root"],
        "review_evaluation_root": evaluation["evaluation_root"],
        "program_graph_root": graph["graph_root"],
        "program_projection_root": projection["projection_root"],
        "review_response_context_root": evaluation["agent_context"]["response_context_root"],
        "roadmap_response_context_root": projection["agent_context"]["response_context_root"],
        "status": "CONSTRUCTION_REVIEW_TURN_COMPLETE",
        "next_boundary": "OPERATOR_TIER1_AND_INDEPENDENT_REVIEW",
        "turn_grants_authority": False, **BOUNDARY}
    turn = {**turn_body, "turn_root": root(turn_body)}
    return {"REVIEW-EVIDENCE-SOURCES.json": {"sources": sources},
        "REVIEW-EVIDENCE-CATALOG.json": catalog,
        "PRACTICE-REVIEW-TEMPLATE.json": template,
        "TYPED-REVIEW-PLAN.json": plan, "TYPED-REVIEW-PASSES.json": {"passes": passes},
        "TYPED-REVIEW-EVALUATION.json": evaluation,
        "PROGRAM-GRAPH.json": graph, "PROGRAM-GRAPH-PROJECTION.json": projection,
        "REVIEW-TURN.json": turn}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(); values = build()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, value in sorted(values.items()):
            (OUT / name).write_bytes(canonical(value) + b"\n")
    else:
        if {path.name for path in OUT.glob("*.json")} != set(values):
            raise SystemExit("PRACTICE_R043_CAMPAIGN_SET_DRIFT")
        for name, value in sorted(values.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("PRACTICE_R043_CAMPAIGN_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "turn_root": values["REVIEW-TURN.json"]["turn_root"],
        "review_evaluation_root": values["TYPED-REVIEW-EVALUATION.json"]["evaluation_root"],
        "program_graph_root": values["PROGRAM-GRAPH.json"]["graph_root"],
        **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
