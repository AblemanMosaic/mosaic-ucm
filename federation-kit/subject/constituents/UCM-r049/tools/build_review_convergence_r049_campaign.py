#!/usr/bin/env python3
"""Build and verify the r049 institutional review-convergence campaign."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "campaign/review-convergence-r049"
PREDECESSOR = ROOT / "campaign/review-convergence-r048"
RETURN = ROOT / "review/r048-independent-return"
OPERATOR_EVIDENCE = (ROOT /
    "dist/UCM-r048-REVIEW-CONVERGENCE-OPERATOR-REVIEW-READY-REPAIRED-r001/"
    "handoff/UCM-r048-REVIEW-CONVERGENCE-TIER1-EVIDENCE-57e3d870cd685dbc.zip")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
sys.path.append(str(ROOT / "tools"))

from uclop.canonical import root
from ucm.pippi_global import BOUNDARY
from ucm.practice_registry import build_practice_registry
from ucm.program_graph import build_program_graph, project_program_graph
from ucm.review_convergence import (
    build_review_convergence_freeze,
    build_review_convergence_mutation,
    build_review_convergence_mutation_journal,
    build_review_convergence_policy,
    build_review_packaging_admission,
    evaluate_review_convergence,
)
from ucm.review_evidence import build_review_evidence_catalog
from ucm.typed_review import build_typed_review_plan, evaluate_typed_review
from review_convergence_r049_attacks import ATTACKS, run_attack_denominator


LANES = (
    "HAPPY_PATH", "SEMANTIC_CORRECTNESS", "ARCHITECTURE_CONFORMANCE",
    "EVIDENCE_CUSTODY", "FAIL_CLOSED_HARDENING", "RECOVERY_UNCERTAINTY",
    "PORTABILITY_DETERMINISM", "PERFORMANCE_RESOURCE", "HUMAN_PROJECTION",
    "INTEGRATION_INTEROP", "PACKAGING_RELEASE",
)
FAMILIES = (
    "BOUNDARY_INCOMPLETENESS", "PROJECTION_STATUS_COHERENCE",
    "PROXY_VERIFICATION", "SELF_ATTESTATION", "SEMANTIC_RECEIPT_DETERMINISM",
)
CASES = (
    "case.complete-attack-denominator", "case.complete-dependency-closure",
    "case.path-private-semantic-records", "case.successor-packaging-admission",
    "case.support-record-resolution", "case.typed-court-results",
)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(name, value):
    (OUT / name).write_bytes(canonical(value) + b"\n")


def candidate_manifest():
    names = []
    for base, patterns in (
        (ROOT / "src", ("*.py",)), (ROOT / "tests", ("*.py",)),
        (ROOT / "tools", ("*.py",)), (ROOT / "docs", ("*.md",)),
        (ROOT / "spec", ("*.json", "*.md")),
        (ROOT / "completions", ("*",)),
        (ROOT / "integration/amcas-parity", ("*.json",)),
        (ROOT / "vendor/ugk-adaptive-profile", ("*.json",)),
        (ROOT / "skill/ucm-pippi-mediated-agent", ("*.md",)),
    ):
        for pattern in patterns:
            names.extend(path.relative_to(ROOT).as_posix()
                         for path in base.rglob(pattern)
                         if path.is_file() and "__pycache__" not in path.parts)
    rows = []
    for name in sorted(set(names)):
        raw = (ROOT / name).read_bytes()
        rows.append({"path": name, "bytes": len(raw), "sha256": sha(raw)})
    body = {"schema": "mosaic.ucm.review-convergence-candidate.v0.3",
            "engineering_revision": "r049", "members": rows,
            "member_count": len(rows), **BOUNDARY}
    return {**body, "candidate_root": root(body)}


def bootstrap():
    candidate = candidate_manifest()
    predecessor = load(PREDECESSOR / "CANDIDATE-MANIFEST.json")
    predecessor_graph = load(PREDECESSOR / "PROGRAM-GRAPH.json")
    predecessor_review = load(PREDECESSOR / "TYPED-REVIEW-PLAN.json")
    previous_journal = load(PREDECESSOR / "MUTATION-JOURNAL.json")
    mutations = list(previous_journal["mutations"])
    review_raw = (RETURN / "REVIEWER-EVIDENCE.zip").read_bytes()
    operator_raw = OPERATOR_EVIDENCE.read_bytes()
    with zipfile.ZipFile(OPERATOR_EVIDENCE) as archive:
        operator_result = json.loads(archive.read("TIER1-RESULT.json"))
    operator_body = {key: value for key, value in operator_result.items()
                     if key != "court_root"}
    if (root(operator_body) != operator_result.get("court_root")
            or operator_result.get("subject_root") != predecessor["candidate_root"]
            or operator_result.get("status") != "PASS"):
        raise SystemExit("R049_PREDECESSOR_OPERATOR_EVIDENCE_INVALID")
    mutation = build_review_convergence_mutation(
        mutation_id="ucm.r049.institutional-correction", sequence=len(mutations) + 1,
        predecessor_candidate_root=predecessor["candidate_root"],
        resulting_candidate_root=candidate["candidate_root"],
        predecessor_mutation_root=mutations[-1]["mutation_root"],
        work_unit_root=root({"program": "ucm.r049", "acceptance": list(CASES)}),
        change_root=root(candidate["members"]), evidence_root=sha(review_raw))
    journal = build_review_convergence_mutation_journal(
        baseline_candidate_root=previous_journal["baseline_candidate_root"],
        mutations=[*mutations, mutation])
    provenance_body = {
        "schema": "mosaic.ucm.review-return-provenance.v0.1",
        "review_id": "r048-independent-return",
        "review_archive_sha256": sha(review_raw),
        "report_sha256": sha((RETURN / "REPORT.md").read_bytes()),
        "findings_sha256": sha((RETURN / "FINDINGS.json").read_bytes()),
        "recompute_sha256": sha((RETURN / "RECOMPUTE.json").read_bytes()),
        "disposition": "ACCEPTED_AS_R049_PREDECESSOR_DIAGNOSTIC", **BOUNDARY}
    disposition_body = {
        "schema": "mosaic.ucm.review-convergence-predecessor-disposition.v0.1",
        "predecessor_candidate_root": predecessor["candidate_root"],
        "predecessor_program_graph_root": predecessor_graph["graph_root"],
        "predecessor_review_plan_root": predecessor_review["review_plan_root"],
        "predecessor_freeze_preserved": True,
        "predecessor_freeze_supported": False, "superseding_revision": "r049",
        "reason_codes": ["R48_HOST_PRIVATE_SEMANTIC_RECORDS",
                         "R48_TIMING_PATH_ATTACK_VACUOUS",
                         "R48_GENERATED_CONTRACT_CLOSURE_INCOMPLETE"],
        **BOUNDARY}
    operator_provenance_body = {
        "schema": "mosaic.ucm.review-operator-evidence-provenance.v0.1",
        "engineering_revision": "r048",
        "operator_evidence_sha256": sha(operator_raw),
        "operator_court_root": operator_result["court_root"],
        "operator_kit_root": operator_result["operator_kit_root"],
        "subject_root": operator_result["subject_root"],
        "status": "PASS",
        "builder_authored": True,
        "operator_executed": True,
        "disposition": "ACCEPTED_AS_PREDECESSOR_OPERATOR_EVIDENCE",
        **BOUNDARY,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    write("CANDIDATE-MANIFEST.json", candidate)
    write("MUTATION-JOURNAL.json", journal)
    write("REVIEW-RETURN-PROVENANCE.json",
          {**provenance_body, "provenance_root": root(provenance_body)})
    write("PREDECESSOR-DISPOSITION.json",
          {**disposition_body, "disposition_root": root(disposition_body)})
    write("PREDECESSOR-OPERATOR-EVIDENCE.json",
          {**operator_provenance_body,
           "provenance_root": root(operator_provenance_body)})
    return candidate, journal


def attacks():
    candidate = load(OUT / "CANDIDATE-MANIFEST.json")
    journal = load(OUT / "MUTATION-JOURNAL.json")
    result = run_attack_denominator(
        subject_root=candidate["candidate_root"],
        mutation_journal_root=journal["mutation_journal_root"],
        producer_paths=[ROOT / "tools/review_convergence_r049_attacks.py",
                        ROOT / "src/ucm/review_convergence.py",
                        ROOT / "src/ucm/review_evidence.py",
                        ROOT / "src/ucm/review_anchors.py",
                        ROOT / "src/ucm/pippi_dashboard.py"],
        producer_root=ROOT)
    write("ATTACK-OBSERVATIONS.json", {"attacks": result["attack_observations"]})
    write("ATTACK-EVIDENCE-SOURCES.json", {"sources": result["review_evidence_sources"]})
    write("ATTACK-CASE-RESULTS.json", {"cases": result["case_results"]})
    return result


def node(node_id, kind, title, status, *, check=None, evidence=(), reasons=()):
    return {"node_id": node_id, "kind": kind, "title": title, "status": status,
            "acceptance_predicate_id": ("predicate." + node_id[5:]
                                         if kind == "ACCEPTANCE_CASE" else None),
            "direct_check_id": check, "evidence_roots": sorted(evidence),
            "priority": 100, "risk_reduction": 100, "unblock_value": 100,
            "estimated_cost": 5, "reason_codes": sorted(reasons)}


def build_records():
    candidate = candidate_manifest()
    if candidate != load(OUT / "CANDIDATE-MANIFEST.json"):
        raise SystemExit("R049_CANDIDATE_DRIFT_AFTER_SATURATION")
    journal = load(OUT / "MUTATION-JOURNAL.json")
    predecessor_disposition = load(OUT / "PREDECESSOR-DISPOSITION.json")
    passes = [load(OUT / f"REVIEW-PASS-{sequence}.json") for sequence in (1, 2)]
    sources = []
    for sequence in (1, 2):
        pass_sources = load(OUT / f"REVIEW-EVIDENCE-SOURCES-PASS-{sequence}.json")["sources"]
        if sequence == 1:
            pass_sources = [row for row in pass_sources
                            if not row["record"]["check_id"].startswith(
                                "review.r049.closure.")]
        sources.extend(pass_sources)
    sources.extend(load(OUT / "ATTACK-EVIDENCE-SOURCES.json")["sources"])
    sources = sorted(sources, key=lambda row: row["record"]["record_root"])
    catalog = build_review_evidence_catalog(
        subject_root=candidate["candidate_root"], sources=sources)
    latest = passes[-1]
    pass_lane_checks = [{row["lane_id"]: row for row in review_pass["lane_observations"]}
                        for review_pass in passes]
    by_check = {source["record"]["check_id"]: source["record"] for source in sources}
    lane_checks = {row["lane_id"]: row for row in latest["lane_observations"]}
    case_checks = {case_id: "review.r049.closure." + case_id.removeprefix("case.")
                   for case_id in CASES}

    registry = build_practice_registry()
    nodes = [
        node("goal.r049", "GOAL", "Institutional review convergence", "CLOSED",
             reasons=["LOCAL_SATURATION_COMPLETE"]),
        node("stage.local-saturation", "STAGE", "Local saturation campaign", "CLOSED",
             reasons=["TWO_POST_MUTATION_QUIET_PASSES"]),
    ]
    for case_id in CASES:
        check_id = case_checks[case_id]; record = by_check[check_id]
        nodes.append(node(case_id, "ACCEPTANCE_CASE",
                          case_id.removeprefix("case.").replace("-", " "), "CLOSED",
                          check=check_id, evidence=[record["record_root"]],
                          reasons=["DIRECT_CHECK_RESOLVED"]))
    nodes.append(node("work.r049-saturation", "WORK_UNIT",
                      "Complete repair, attacks, and quiet passes", "CLOSED",
                      reasons=["ALL_ACCEPTANCE_CASES_CLOSED"]))
    edges = []
    for case_id in CASES:
        edges.append({"edge_id": "edge.goal." + case_id[5:], "kind": "REFINES_AND",
                      "source_id": "goal.r049", "target_id": case_id,
                      "evidence_root": None})
        edges.append({"edge_id": "edge.work." + case_id[5:], "kind": "ADDRESSES",
                      "source_id": "work.r049-saturation", "target_id": case_id,
                      "evidence_root": by_check[case_checks[case_id]]["record_root"]})
    graph = build_program_graph(
        graph_id="ucm.r049.review-convergence",
        specification={"objective": "Close r048 review findings through one local saturation campaign",
                       "outcome_ids": ["outcome.freeze-ready", "outcome.operator-kit-ready"]},
        cm1={"required_acceptance_case_ids": sorted(CASES),
             "closure_requires_evidence": True, "prerequisite_acyclic": True,
             "unknown_status_fails_closed": True},
        cm2={"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
             "tie_break": "NODE_ID_ASCENDING"},
        instance_configuration={
            "project_root": root("ucm-r049-review-convergence"),
            "subject_root": candidate["candidate_root"],
            "journal_head_root": journal["mutation_journal_root"],
            "standards_root": registry["registry_root"],
            "owner_role_ids": ["role.governor"],
            "environment_roots": [root("portable-python-builder")],
            "budget": {"maximum_active_work": 1, "maximum_estimated_cost": 100},
            "review_evidence_catalog": catalog, "review_evidence_sources": sources,
            "expected_review_evidence_catalog_root": catalog["catalog_root"]},
        predecessor_graph_root=predecessor_disposition["predecessor_program_graph_root"],
        nodes=nodes, edges=edges)
    projection = project_program_graph(graph, graph["graph_root"])

    obligations = []; lane_rows = []
    for lane in LANES:
        obs = lane_checks[lane]
        obligation = {"obligation_id": "review." + lane.lower(),
                      "criterion_id": "criterion." + lane.lower(),
                      "predicate_id": "predicate." + lane.lower(),
                      "direct_check_ids": sorted(
                          row[lane]["check_id"] for row in pass_lane_checks),
                      "minimum_independence": "BUILDER", "required_method": "TEST",
                      "required_depth": "COMPREHENSIVE",
                      "required_coverage": "EXHAUSTIVE_DECLARED_DENOMINATOR",
                      "expected_status": "PASS"}
        obligations.append(obligation)
        lane_rows.append({"lane_id": lane, "applicability": "APPLICABLE",
                          "objective": "Review r049 in " + lane,
                          "obligations": [obligation]})
    plan = build_typed_review_plan(
        review_id="review.ucm.r049.local-saturation",
        specification={"objective": "Review exact r049 candidate after all repairs",
                       "subject_class": "UCM_REVIEW_CONVERGENCE_CANDIDATE"},
        cm1={"required_lane_ids": sorted(LANES),
             "required_obligation_ids": sorted(row["obligation_id"] for row in obligations),
             "closure_requires_direct_predicate": True,
             "counterevidence_preserved": True, "unknown_fails_closed": True},
        cm2={"lane_order": list(LANES), "quiet_pass_window": 2,
             "severity_order": ["CRITICAL", "HIGH", "MED", "LOW", "INFO"]},
        instance_configuration={
            "subject_root": candidate["candidate_root"],
            "artifact_roots": [candidate["candidate_root"]],
            "scope_roots": [graph["graph_root"]],
            "reviewer_role_roots": [root("role.builder-reviewer")],
            "environment_roots": [root("portable-python-builder")],
            "tool_roots": [root("ucm.review-convergence.v0.3")],
            "budget": {"maximum_passes": 6, "maximum_observations": 256}},
        predecessor_review_root=predecessor_disposition["predecessor_review_plan_root"],
        lanes=lane_rows)
    typed_passes = []
    for sequence, review_pass in enumerate(passes, start=1):
        observations = {row["lane_id"]: row for row in review_pass["lane_observations"]}
        typed_passes.append({
            "pass_id": f"typed-review.r049.pass-{sequence}",
            "plan_root": plan["review_plan_root"],
            "subject_root": candidate["candidate_root"],
            "reviewer_root": root("role.builder-reviewer"), "independence": "BUILDER",
            "new_actionable_finding_count": 0,
            "observations": [{"obligation_id": "review." + lane.lower(),
                "predicate_id": "predicate." + lane.lower(),
                "check_id": observations[lane]["check_id"], "status": "PASS",
                "evidence_roots": observations[lane]["evidence_roots"],
                "counterevidence_roots": [],
                "notes": "Direct r049 post-mutation quiet-pass observation."}
                for lane in sorted(LANES)]})
    typed_eval = evaluate_typed_review(
        plan=plan, expected_plan_root=plan["review_plan_root"],
        passes=typed_passes, findings=[], evidence_catalog=catalog,
        evidence_sources=sources,
        expected_evidence_catalog_root=catalog["catalog_root"])
    policy = build_review_convergence_policy(
        policy_id="ucm.r049.review-convergence",
        baseline_subject_root=journal["baseline_candidate_root"],
        review_program_root=plan["review_plan_root"],
        program_graph_root=graph["graph_root"],
        required_finding_family_ids=sorted(FAMILIES),
        required_acceptance_case_ids=sorted(CASES),
        required_lane_ids=sorted(LANES),
        required_attack_obligation_ids=sorted(ATTACKS),
        quiet_pass_window=2, maximum_repair_rounds=4)
    family_by = {row["family_id"]: row for row in latest["family_observations"]}
    families = [{"family_id": family, "status": "CLOSED",
                 "recurrence_count": 4 if family == "BOUNDARY_INCOMPLETENESS" else 2,
                 "adjacent_surface_ids": ["catalog", "court", "dashboard", "packaging"],
                 "direct_check_id": family_by[family]["check_id"],
                 "evidence_roots": family_by[family]["evidence_roots"]}
                for family in sorted(FAMILIES)]
    cases = [{"case_id": case_id, "status": "CLOSED",
              "direct_check_id": case_checks[case_id],
              "evidence_roots": [by_check[case_checks[case_id]]["record_root"]]}
             for case_id in sorted(CASES)]
    attack_observations = load(OUT / "ATTACK-OBSERVATIONS.json")["attacks"]
    evaluation = evaluate_review_convergence(
        policy=policy, expected_policy_root=policy["policy_root"],
        current_candidate_root=candidate["candidate_root"], repair_round=2,
        mutation_journal=journal,
        expected_mutation_journal_root=journal["mutation_journal_root"],
        review_evidence_catalog=catalog, review_evidence_sources=sources,
        expected_review_evidence_catalog_root=catalog["catalog_root"],
        finding_families=families, acceptance_cases=cases,
        attack_observations=attack_observations, review_passes=passes)
    freeze = build_review_convergence_freeze(
        evaluation=evaluation, expected_evaluation_root=evaluation["evaluation_root"])
    admission = build_review_packaging_admission(
        freeze=freeze, expected_freeze_root=freeze["freeze_root"],
        package_purpose="INDEPENDENT_REVIEW")
    status_body = {
        "schema": "mosaic.ucm.review-convergence-campaign-status.v0.2",
        "engineering_revision": "r049", "subject_root": candidate["candidate_root"],
        "program_graph_root": graph["graph_root"],
        "program_projection_root": projection["projection_root"],
        "review_plan_root": plan["review_plan_root"],
        "review_evidence_catalog_root": catalog["catalog_root"],
        "review_evaluation_root": typed_eval["evaluation_root"],
        "saturation_status": typed_eval["saturation_status"],
        "open_finding_count": typed_eval["open_finding_count"],
        "mutation_journal_root": journal["mutation_journal_root"],
        "policy_root": policy["policy_root"], "evaluation_root": evaluation["evaluation_root"],
        "freeze_root": freeze["freeze_root"],
        "packaging_admission_root": admission["admission_root"],
        "phase": evaluation["phase"], "program_state": "CLOSED",
        "freeze_eligible": evaluation["freeze_eligible"],
        "next_action": "BUILD_EXACT_OPERATOR_AND_INDEPENDENT_REVIEW_PACKAGES",
        "execution_authorized": False, "status_is_authority": False,
        "publication_proposed": False, **BOUNDARY}
    return {
        "CANDIDATE-MANIFEST.json": candidate,
        "MUTATION-JOURNAL.json": journal,
        "REVIEW-EVIDENCE-SOURCES.json": {"sources": sources},
        "REVIEW-EVIDENCE-CATALOG.json": catalog,
        "PROGRAM-GRAPH.json": graph, "PROGRAM-GRAPH-PROJECTION.json": projection,
        "TYPED-REVIEW-PLAN.json": plan,
        "TYPED-REVIEW-PASS-1.json": typed_passes[0],
        "TYPED-REVIEW-PASS-2.json": typed_passes[1],
        "TYPED-REVIEW-EVALUATION.json": typed_eval,
        "REVIEW-CONVERGENCE-POLICY.json": policy,
        "REVIEW-CONVERGENCE-EVALUATION.json": evaluation,
        "REVIEW-CONVERGENCE-FREEZE.json": freeze,
        "REVIEW-PACKAGING-ADMISSION.json": admission,
        "CAMPAIGN-FINAL-STATUS.json": {
            **status_body, "campaign_status_root": root(status_body)},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--bootstrap", action="store_true")
    mode.add_argument("--attacks", action="store_true")
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.bootstrap:
        candidate, journal = bootstrap()
        result = {"status": "PASS", "mode": "BOOTSTRAP",
                  "candidate_root": candidate["candidate_root"],
                  "mutation_journal_root": journal["mutation_journal_root"]}
    elif args.attacks:
        attack_result = attacks()
        result = {"status": "PASS", "mode": "ATTACKS",
                  "attack_count": len(attack_result["attack_observations"])}
    else:
        records = build_records()
        if args.write:
            for name, value in sorted(records.items()):
                write(name, value)
        else:
            for name, value in sorted(records.items()):
                if (OUT / name).read_bytes() != canonical(value) + b"\n":
                    raise SystemExit("R049_RECORD_DRIFT:" + name)
        evaluation = records["REVIEW-CONVERGENCE-EVALUATION.json"]
        result = {"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
                  "candidate_root": records["CANDIDATE-MANIFEST.json"]["candidate_root"],
                  "phase": evaluation["phase"],
                  "freeze_eligible": evaluation["freeze_eligible"]}
    print(json.dumps({**result, **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

