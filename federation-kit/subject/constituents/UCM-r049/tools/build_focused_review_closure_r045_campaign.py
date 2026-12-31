#!/usr/bin/env python3
"""Build/check the r045 Program Graph, Typed Review, anchors, and verdict axes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "campaign/focused-review-closure-r045"
QUALIFICATION = ROOT / "evidence/focused-review-closure-r045/FOCUSED-QUALIFICATION.json"
DIAGNOSTICS = ROOT / "evidence/focused-review-closure-r045/FOCUSED-DIAGNOSTICS.json"
PROGRAM = ROOT / "program/focused-review-closure-r045"
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(1, str(ROOT / "tools"))

from build_focused_review_closure_r045_program import CASES, canonical
from uclop.canonical import root
from ucm.focused_qualification import (validate_focused_diagnostics,
                                       validate_focused_qualification)
from ucm.pippi_global import BOUNDARY
from ucm.practice_registry import build_practice_registry, build_practice_review_template
from ucm.program_graph import build_program_graph, project_program_graph
from ucm.projection_status import build_program_status
from ucm.review_anchors import build_review_closure_anchors
from ucm.review_evidence import build_review_evidence_catalog
from ucm.review_verdicts import build_review_verdict_axes
from ucm.typed_review import build_typed_review_plan, evaluate_typed_review


LANE_BY_INDEX = (
    "EVIDENCE_CUSTODY", "PORTABILITY_DETERMINISM", "FAIL_CLOSED_HARDENING",
    "ARCHITECTURE_CONFORMANCE", "HUMAN_PROJECTION", "PACKAGING_RELEASE",
    "FAIL_CLOSED_HARDENING", "ARCHITECTURE_CONFORMANCE",
)
CRITERIA = (
    "REPLAY_INPUT_CLOSURE", "SEMANTIC_OUTCOME_CANONICAL",
    "FOCUSED_RELEASE_IDENTITY_SEPARATION", "EXPECTED_ANCHOR_EXTERNAL_TO_SUBJECT",
    "UNANCHORED_PROJECTION_LABELLED", "VERDICT_AXES_EXPLICIT",
    "TYPED_REFUSAL_EVIDENCE", "VOLATILE_DIAGNOSTICS_SEPARATELY_BOUND",
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build():
    qualification = load(QUALIFICATION)
    diagnostics = load(DIAGNOSTICS)
    subject = qualification["subject_denominator_root"]
    dependency = qualification["dependency_denominator_root"]
    validate_focused_qualification(
        qualification, expected_qualification_root=qualification["qualification_root"],
        expected_subject_root=subject, expected_dependency_root=dependency)
    validate_focused_diagnostics(
        diagnostics, expected_diagnostic_root=diagnostics["diagnostic_root"],
        expected_qualification_root=qualification["qualification_root"])
    if qualification["status"] != "PASS":
        raise SystemExit("FOCUSED_R045_QUALIFICATION_NOT_PASS")
    sources = [{"source_kind": "FOCUSED_QUALIFICATION", "record": qualification}]
    catalog = build_review_evidence_catalog(subject_root=subject, sources=sources)
    registry = build_practice_registry()
    template = build_practice_review_template(
        practice_ids=["BOUNDARY_INCOMPLETENESS", "PROJECTION_STATUS_COHERENCE",
                      "PROXY_VERIFICATION", "SELF_ATTESTATION",
                      "SEMANTIC_DENOMINATOR_SHRINKAGE",
                      "SEMANTIC_RECEIPT_DETERMINISM", "SUBJECT_DRIFT"],
        subject_root=subject)
    obligations = []
    lane_map = {}
    for index, ((check_id, _title), lane, criterion) in enumerate(
            zip(CASES, LANE_BY_INDEX, CRITERIA), 1):
        obligation = {
            "obligation_id": f"r045.obligation.{index:02d}",
            "criterion_id": criterion,
            "predicate_id": f"r045.predicate.{index:02d}",
            "direct_check_ids": [check_id], "minimum_independence": "BUILDER",
            "required_method": "TEST", "required_depth": "COMPREHENSIVE",
            "required_coverage": "EXHAUSTIVE_DECLARED_DENOMINATOR",
            "expected_status": "PASS",
        }
        obligations.append(obligation); lane_map.setdefault(lane, []).append(obligation)
    lane_rows = [{"lane_id": lane, "applicability": "APPLICABLE",
                  "objective": "Directly exercise the declared r045 predicates",
                  "obligations": lane_map[lane]} for lane in sorted(lane_map)]
    lanes = [row["lane_id"] for row in lane_rows]
    plan = build_typed_review_plan(
        review_id="review.focused-review-closure-r045",
        specification={"objective": "Review all r044 focused-review residuals in one bounded successor",
                       "subject_class": "UCM_R045_FOCUSED_REVIEW_CLOSURE"},
        cm1={"required_lane_ids": sorted(lanes),
             "required_obligation_ids": sorted(row["obligation_id"] for row in obligations),
             "closure_requires_direct_predicate": True,
             "counterevidence_preserved": True, "unknown_fails_closed": True},
        cm2={"lane_order": lanes, "quiet_pass_window": 2,
             "severity_order": ["CRITICAL", "HIGH", "MED", "LOW", "INFO"]},
        instance_configuration={"subject_root": subject,
            "artifact_roots": sorted([registry["registry_root"],
                                      diagnostics["diagnostic_root"]]),
            "scope_roots": [template["template_root"]],
            "reviewer_role_roots": [root("r045-builder-reviewer")],
            "environment_roots": [root("python-focused-qualification-r045")],
            "tool_roots": [root("stdlib-unittest-and-r045-builders")],
            "budget": {"maximum_passes": 4, "maximum_observations": 48}},
        predecessor_review_root=None, lanes=lane_rows)
    observations = [{"obligation_id": row["obligation_id"],
        "predicate_id": row["predicate_id"], "check_id": row["direct_check_ids"][0],
        "status": "PASS", "evidence_roots": [qualification["qualification_root"]],
        "counterevidence_roots": [],
        "notes": "The exact r045 focused unittest directly exercised this predicate."}
        for row in obligations]
    passes = [{"pass_id": pass_id, "plan_root": plan["review_plan_root"],
        "subject_root": subject, "reviewer_root": root(pass_id + ".builder"),
        "independence": "BUILDER", "new_actionable_finding_count": 0,
        "observations": observations} for pass_id in ("r045.pass.1", "r045.pass.2")]
    evaluation = evaluate_typed_review(
        plan=plan, expected_plan_root=plan["review_plan_root"], passes=passes,
        findings=[], evidence_catalog=catalog, evidence_sources=sources,
        expected_evidence_catalog_root=catalog["catalog_root"])
    nodes = [{"node_id": "goal.r045", "kind": "GOAL",
        "title": "Close the r044 focused-review residuals", "status": "ACTIVE",
        "acceptance_predicate_id": None, "direct_check_id": None,
        "evidence_roots": [evaluation["evaluation_root"]], "priority": 100,
        "risk_reduction": 100, "unblock_value": 100, "estimated_cost": 20,
        "reason_codes": ["CONSTRUCTION_SATURATED_OPERATOR_PENDING"]}]
    edges = []
    for index, (check_id, title) in enumerate(CASES, 1):
        case_id = f"case.frc045.{index:02d}"; work_id = f"work.frc045.{index:02d}"
        nodes.extend([
            {"node_id": case_id, "kind": "ACCEPTANCE_CASE", "title": title,
             "status": "CLOSED", "acceptance_predicate_id": f"predicate.frc045.{index:02d}",
             "direct_check_id": check_id, "evidence_roots": [qualification["qualification_root"]],
             "priority": 90, "risk_reduction": 90, "unblock_value": 80,
             "estimated_cost": 3, "reason_codes": ["FOCUSED_DIRECT_CHECK_PASS"]},
            {"node_id": work_id, "kind": "WORK_UNIT", "title": "Construct " + title,
             "status": "CLOSED", "acceptance_predicate_id": None, "direct_check_id": None,
             "evidence_roots": [qualification["qualification_root"]],
             "priority": 80, "risk_reduction": 80, "unblock_value": 70,
             "estimated_cost": 3, "reason_codes": ["FOCUSED_QUALIFICATION_BOUND"]},
        ])
        edges.extend([
            {"edge_id": f"edge.goal.{index:02d}", "kind": "REFINES_AND",
             "source_id": "goal.r045", "target_id": case_id, "evidence_root": None},
            {"edge_id": f"edge.address.{index:02d}", "kind": "ADDRESSES",
             "source_id": work_id, "target_id": case_id,
             "evidence_root": qualification["qualification_root"]},
        ])
    nodes.extend([
        {"node_id": "work.operator", "kind": "WORK_UNIT", "title": "User runs r045 Tier 1",
         "status": "READY", "acceptance_predicate_id": None, "direct_check_id": None,
         "evidence_roots": [], "priority": 95, "risk_reduction": 95,
         "unblock_value": 100, "estimated_cost": 5, "reason_codes": ["USER_OPERATION_PENDING"]},
        {"node_id": "work.independent", "kind": "WORK_UNIT", "title": "Independent focused review",
         "status": "PLANNED", "acceptance_predicate_id": None, "direct_check_id": None,
         "evidence_roots": [], "priority": 70, "risk_reduction": 90,
         "unblock_value": 80, "estimated_cost": 8, "reason_codes": ["OPERATOR_PREDECESSOR_REQUIRED"]},
    ])
    for index in range(1, len(CASES) + 1):
        edges.append({"edge_id": f"edge.operator.{index:02d}", "kind": "PREREQUISITE",
                      "source_id": f"work.frc045.{index:02d}",
                      "target_id": "work.operator", "evidence_root": None})
    edges.append({"edge_id": "edge.independent", "kind": "PREREQUISITE",
                  "source_id": "work.operator", "target_id": "work.independent",
                  "evidence_root": None})
    graph = build_program_graph(
        graph_id="ucm.focused-review-closure-r045",
        specification={"objective": "Close r044 focused-review findings without widening the release claim",
                       "outcome_ids": ["outcome.r045.focused-pass", "outcome.r045.operator-ready"]},
        cm1={"required_acceptance_case_ids": sorted(
                row["node_id"] for row in nodes if row["kind"] == "ACCEPTANCE_CASE"),
             "closure_requires_evidence": True, "prerequisite_acyclic": True,
             "unknown_status_fails_closed": True},
        cm2={"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
             "tie_break": "NODE_ID_ASCENDING"},
        instance_configuration={"project_root": root("ucm-v0.1-r045"),
             "subject_root": subject, "journal_head_root": root("r045-review-turn"),
             "standards_root": registry["registry_root"],
             "owner_role_ids": ["role.governor"],
             "environment_roots": [root("python-focused-qualification-r045")],
             "budget": {"maximum_active_work": 1, "maximum_estimated_cost": 1000},
             "review_evidence_catalog": catalog, "review_evidence_sources": sources,
             "expected_review_evidence_catalog_root": catalog["catalog_root"]},
        predecessor_graph_root=load(ROOT / "campaign/practice-closure-r044/PROGRAM-GRAPH.json")["graph_root"],
        nodes=nodes, edges=edges)
    projection = project_program_graph(
        graph, graph["graph_root"],
        expected_review_evidence_catalog_root=catalog["catalog_root"],
        expected_subject_root=subject)
    program = load(PROGRAM / "PROGRAM.json")
    status = build_program_status(
        program_root=program["program_root"], subject_root=subject,
        predecessor_status_root=load(ROOT / "campaign/practice-closure-r044/PROGRAM-STATUS.json")["status_root"],
        axes={"construction": "PASS", "focused_qualification": "PASS",
              "operator_tier1": "NOT_RUN", "independent_review": "NOT_PERFORMED",
              "release_qualification": "NOT_RUN", "publication": "NOT_PROPOSED",
              "overall_goal": "ACTIVE"},
        evidence_roots={"construction": [evaluation["evaluation_root"]],
              "focused_qualification": [qualification["qualification_root"]],
              "operator_tier1": [], "independent_review": [],
              "release_qualification": [], "publication": [], "overall_goal": []},
        next_boundary="USER_RUN_OPERATOR_TIER1")
    anchors = build_review_closure_anchors(
        subject_root=subject, qualification_root=qualification["qualification_root"],
        evidence_catalog_root=catalog["catalog_root"],
        evidence_source_roots=catalog["source_roots"],
        review_plan_root=plan["review_plan_root"],
        program_graph_root=graph["graph_root"], program_status_root=status["status_root"])
    verdict = build_review_verdict_axes(
        focused_subject_root=subject, focused_outcome="PASS",
        focused_evidence_roots=[qualification["qualification_root"]],
        full_release_root=None, full_release_outcome="NOT_IN_DENOMINATOR",
        full_release_evidence_roots=[])
    turn_body = {"schema": "mosaic.ucm.focused-review-r045-turn.v0.1",
        "subject_root": subject, "program_root": program["program_root"],
        "anchor_root": anchors["anchor_root"], "verdict_root": verdict["verdict_root"],
        "diagnostic_root": diagnostics["diagnostic_root"],
        "review_evaluation_root": evaluation["evaluation_root"],
        "program_graph_root": graph["graph_root"], "program_status_root": status["status_root"],
        "status": "FOCUSED_CONSTRUCTION_SATURATED_OPERATOR_PENDING",
        "next_boundary": "USER_RUN_OPERATOR_TIER1",
        "turn_grants_authority": False, **BOUNDARY}
    turn = {**turn_body, "turn_root": root(turn_body)}
    return {"REVIEW-EVIDENCE-SOURCES.json": {"sources": sources},
        "REVIEW-EVIDENCE-CATALOG.json": catalog,
        "PRACTICE-REVIEW-TEMPLATE.json": template,
        "TYPED-REVIEW-PLAN.json": plan, "TYPED-REVIEW-PASSES.json": {"passes": passes},
        "TYPED-REVIEW-EVALUATION.json": evaluation,
        "PROGRAM-GRAPH.json": graph, "PROGRAM-GRAPH-PROJECTION.json": projection,
        "PROGRAM-STATUS.json": status, "EXTERNAL-ANCHORS.json": anchors,
        "PROGRAM-REVIEW-ANCHORS.json": anchors,
        "REVIEW-VERDICT-AXES.json": verdict, "REVIEW-TURN.json": turn}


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
            raise SystemExit("FOCUSED_R045_CAMPAIGN_SET_DRIFT")
        for name, value in sorted(values.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("FOCUSED_R045_CAMPAIGN_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "anchor_root": values["EXTERNAL-ANCHORS.json"]["anchor_root"],
        "verdict_root": values["REVIEW-VERDICT-AXES.json"]["verdict_root"],
        "program_graph_root": values["PROGRAM-GRAPH.json"]["graph_root"],
        **BOUNDARY}, sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
