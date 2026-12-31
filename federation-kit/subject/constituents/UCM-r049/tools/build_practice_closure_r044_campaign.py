#!/usr/bin/env python3
"""Build/check the r044 Program Graph, Typed Review, anchors, and status."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "campaign/practice-closure-r044"
QUALIFICATION = ROOT / "evidence/practice-closure-r044/FOCUSED-QUALIFICATION.json"
PROGRAM = ROOT / "program/practice-closure-r044"
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(1, str(ROOT / "tools"))

from build_practice_closure_r044_program import CASES, canonical
from uclop.canonical import root
from ucm.pippi_global import BOUNDARY
from ucm.practice_registry import build_practice_registry, build_practice_review_template
from ucm.program_graph import build_program_graph, project_program_graph
from ucm.projection_status import build_program_status
from ucm.review_anchors import build_review_closure_anchors
from ucm.review_evidence import build_review_evidence_catalog
from ucm.typed_review import build_typed_review_plan, evaluate_typed_review


ADMISSION_CHECK = (
    "test_practice_closure_r044.PracticeClosureR044Tests."
    "test_projection_status_coherence_practice_is_typed_and_historically_grounded"
)
CHECKS = [row[0] for row in CASES] + [ADMISSION_CHECK]
LANES = ["ARCHITECTURE_CONFORMANCE", "EVIDENCE_CUSTODY",
         "FAIL_CLOSED_HARDENING", "PORTABILITY_DETERMINISM",
         "HUMAN_PROJECTION", "PACKAGING_RELEASE"]


def build():
    qualification = json.loads(QUALIFICATION.read_text(encoding="utf-8"))
    if qualification.get("status") != "PASS" or qualification.get("engineering_revision") != "r044":
        raise SystemExit("PRACTICE_R044_QUALIFICATION_NOT_PASS")
    subject = qualification["subject_denominator_root"]
    sources = [{"source_kind": "FOCUSED_QUALIFICATION", "record": qualification}]
    catalog = build_review_evidence_catalog(subject_root=subject, sources=sources)
    registry = build_practice_registry()
    template = build_practice_review_template(
        practice_ids=["BOUNDARY_INCOMPLETENESS", "PROJECTION_STATUS_COHERENCE",
                      "PROXY_VERIFICATION", "SELF_ATTESTATION", "SUBJECT_DRIFT"],
        subject_root=subject)
    obligations = []
    lane_rows = []
    for index, check_id in enumerate(CHECKS):
        obligation = {"obligation_id": f"r044.obligation.{index + 1:02d}",
            "criterion_id": (
                "EXPECTED_ANCHOR_EXTERNAL_TO_SUBJECT", "REPLAY_INPUT_CLOSURE",
                "CLAIM_PREDICATE_DIRECTLY_EXERCISED", "EXACT_RUNTIME_ENVELOPE_STABLE",
                "STATUS_AXES_EXPLICIT", "SUCCESSOR_UPDATES_APPEND_ONLY")[index],
            "predicate_id": f"r044.predicate.{index + 1:02d}",
            "direct_check_ids": [check_id], "minimum_independence": "BUILDER",
            "required_method": "TEST", "required_depth": "COMPREHENSIVE",
            "required_coverage": "EXHAUSTIVE_DECLARED_DENOMINATOR",
            "expected_status": "PASS"}
        obligations.append(obligation)
        lane_rows.append({"lane_id": LANES[index], "applicability": "APPLICABLE",
            "objective": "Directly exercise " + obligation["criterion_id"],
            "obligations": [obligation]})
    plan = build_typed_review_plan(
        review_id="review.practice-closure-r044",
        specification={"objective": "Review r043 LOW repairs and status-practice admission",
                       "subject_class": "UCM_R044_PRACTICE_CLOSURE_SUCCESSOR"},
        cm1={"required_lane_ids": sorted(LANES),
             "required_obligation_ids": sorted(row["obligation_id"] for row in obligations),
             "closure_requires_direct_predicate": True,
             "counterevidence_preserved": True, "unknown_fails_closed": True},
        cm2={"lane_order": LANES, "quiet_pass_window": 2,
             "severity_order": ["CRITICAL", "HIGH", "MED", "LOW", "INFO"]},
        instance_configuration={"subject_root": subject,
            "artifact_roots": [registry["registry_root"]],
            "scope_roots": [template["template_root"]],
            "reviewer_role_roots": [root("r044-builder-reviewer")],
            "environment_roots": [root("python-focused-qualification-r044")],
            "tool_roots": [root("stdlib-unittest-and-ucm-builders")],
            "budget": {"maximum_passes": 4, "maximum_observations": 32}},
        predecessor_review_root=None, lanes=lane_rows)
    observations = [{"obligation_id": row["obligation_id"],
        "predicate_id": row["predicate_id"], "check_id": row["direct_check_ids"][0],
        "status": "PASS", "evidence_roots": [qualification["qualification_root"]],
        "counterevidence_roots": [],
        "notes": "The exact r044 focused unittest directly exercised this predicate."}
        for row in obligations]
    passes = [{"pass_id": pass_id, "plan_root": plan["review_plan_root"],
        "subject_root": subject, "reviewer_root": root(pass_id + ".builder"),
        "independence": "BUILDER", "new_actionable_finding_count": 0,
        "observations": observations} for pass_id in ("r044.pass.1", "r044.pass.2")]
    evaluation = evaluate_typed_review(
        plan=plan, expected_plan_root=plan["review_plan_root"], passes=passes,
        findings=[], evidence_catalog=catalog, evidence_sources=sources,
        expected_evidence_catalog_root=catalog["catalog_root"])
    nodes = [{"node_id": "goal.r044", "kind": "GOAL",
        "title": "Close r043 findings and prepare r044 operator review", "status": "ACTIVE",
        "acceptance_predicate_id": None, "direct_check_id": None,
        "evidence_roots": [evaluation["evaluation_root"]], "priority": 100,
        "risk_reduction": 100, "unblock_value": 100, "estimated_cost": 20,
        "reason_codes": ["CONSTRUCTION_SATURATED_OPERATOR_PENDING"]}]
    edges = []
    for index, (check_id, title, _statement) in enumerate(CASES, 1):
        case_id = f"case.pcr044.{index:02d}"; work_id = f"work.pcr044.{index:02d}"
        nodes.extend([
            {"node_id": case_id, "kind": "ACCEPTANCE_CASE", "title": title,
             "status": "CLOSED", "acceptance_predicate_id": f"predicate.pcr044.{index:02d}",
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
             "source_id": "goal.r044", "target_id": case_id, "evidence_root": None},
            {"edge_id": f"edge.address.{index:02d}", "kind": "ADDRESSES",
             "source_id": work_id, "target_id": case_id,
             "evidence_root": qualification["qualification_root"]},
        ])
    nodes.extend([
        {"node_id": "work.operator", "kind": "WORK_UNIT", "title": "User runs r044 Tier 1",
         "status": "READY", "acceptance_predicate_id": None, "direct_check_id": None,
         "evidence_roots": [], "priority": 95, "risk_reduction": 95,
         "unblock_value": 100, "estimated_cost": 5, "reason_codes": ["USER_OPERATION_PENDING"]},
        {"node_id": "work.independent", "kind": "WORK_UNIT", "title": "Independent review",
         "status": "PLANNED", "acceptance_predicate_id": None, "direct_check_id": None,
         "evidence_roots": [], "priority": 70, "risk_reduction": 90,
         "unblock_value": 80, "estimated_cost": 8, "reason_codes": ["OPERATOR_PREDECESSOR_REQUIRED"]},
    ])
    for index in range(1, len(CASES) + 1):
        edges.append({"edge_id": f"edge.operator.{index:02d}", "kind": "PREREQUISITE",
                      "source_id": f"work.pcr044.{index:02d}",
                      "target_id": "work.operator", "evidence_root": None})
    edges.append({"edge_id": "edge.independent", "kind": "PREREQUISITE",
                  "source_id": "work.operator", "target_id": "work.independent",
                  "evidence_root": None})
    graph = build_program_graph(
        graph_id="ucm.practice-closure-r044",
        specification={"objective": "Close r043 findings without status or evidence laundering",
                       "outcome_ids": ["outcome.r044.focused-qualified",
                                       "outcome.r044.operator-ready"]},
        cm1={"required_acceptance_case_ids": sorted(
                row["node_id"] for row in nodes if row["kind"] == "ACCEPTANCE_CASE"),
             "closure_requires_evidence": True, "prerequisite_acyclic": True,
             "unknown_status_fails_closed": True},
        cm2={"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
             "tie_break": "NODE_ID_ASCENDING"},
        instance_configuration={"project_root": root("ucm-v0.1-r044"),
             "subject_root": subject, "journal_head_root": root("r044-review-turn"),
             "standards_root": registry["registry_root"],
             "owner_role_ids": ["role.governor"],
             "environment_roots": [root("python-focused-qualification-r044")],
             "budget": {"maximum_active_work": 1, "maximum_estimated_cost": 1000},
             "review_evidence_catalog": catalog, "review_evidence_sources": sources,
             "expected_review_evidence_catalog_root": catalog["catalog_root"]},
        predecessor_graph_root=json.loads((ROOT / "campaign/practice-registry-r043/PROGRAM-GRAPH.json").read_text(encoding="utf-8"))["graph_root"],
        nodes=nodes, edges=edges)
    projection = project_program_graph(
        graph, graph["graph_root"],
        expected_review_evidence_catalog_root=catalog["catalog_root"],
        expected_subject_root=subject)
    program = json.loads((PROGRAM / "PROGRAM.json").read_text(encoding="utf-8"))
    status = build_program_status(
        program_root=program["program_root"], subject_root=subject,
        predecessor_status_root=None,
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
    turn_body = {"schema": "mosaic.ucm.practice-closure-r044-review-turn.v0.1",
        "subject_root": subject, "program_root": program["program_root"],
        "anchor_root": anchors["anchor_root"],
        "review_evaluation_root": evaluation["evaluation_root"],
        "program_graph_root": graph["graph_root"], "program_status_root": status["status_root"],
        "status": "CONSTRUCTION_REVIEW_SATURATED_OPERATOR_PENDING",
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
            raise SystemExit("PRACTICE_R044_CAMPAIGN_SET_DRIFT")
        for name, value in sorted(values.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("PRACTICE_R044_CAMPAIGN_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "anchor_root": values["EXTERNAL-ANCHORS.json"]["anchor_root"],
        "program_graph_root": values["PROGRAM-GRAPH.json"]["graph_root"],
        "program_status_root": values["PROGRAM-STATUS.json"]["status_root"],
        **BOUNDARY}, sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
