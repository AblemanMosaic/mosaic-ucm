from copy import deepcopy

import pytest

from uclop.canonical import Refusal, root
from ucm.typed_review import (build_typed_review_finding, build_typed_review_plan,
                              evaluate_typed_review)
from ucm.review_evidence import build_review_evidence_catalog, build_review_tool_check


def r(label):
    return root(label)


def plan():
    return build_typed_review_plan(
        review_id="review.r039-r040",
        specification={"objective": "Review TSS closure by typed lane", "subject_class": "UCM_TSS_SUCCESSOR"},
        cm1={"required_lane_ids": ["EVIDENCE_CUSTODY", "SEMANTIC_CORRECTNESS"],
             "required_obligation_ids": ["obligation.matrix", "obligation.snapshot"],
             "closure_requires_direct_predicate": True, "counterevidence_preserved": True,
             "unknown_fails_closed": True},
        cm2={"lane_order": ["SEMANTIC_CORRECTNESS", "EVIDENCE_CUSTODY"], "quiet_pass_window": 2,
             "severity_order": ["CRITICAL", "HIGH", "MED", "LOW", "INFO"]},
        instance_configuration={"subject_root": r("r040-subject"), "artifact_roots": [r("artifact")],
             "scope_roots": [r("scope")], "reviewer_role_roots": [r("reviewer-role")],
             "environment_roots": [r("environment")], "tool_roots": [r("tool")],
             "budget": {"maximum_passes": 4, "maximum_observations": 20}},
        predecessor_review_root=None,
        lanes=[
            {"lane_id": "SEMANTIC_CORRECTNESS", "applicability": "APPLICABLE",
             "objective": "Prove each matrix cell resolves its own predicate", "obligations": [
                {"obligation_id": "obligation.matrix", "criterion_id": "TSS.I15",
                 "predicate_id": "predicate.no-authority", "direct_check_ids": ["test_no_authority_cell"],
                 "minimum_independence": "BUILDER", "required_method": "TEST",
                 "required_depth": "COMPREHENSIVE", "required_coverage": "EXHAUSTIVE_DECLARED_DENOMINATOR",
                 "expected_status": "PASS"}]},
            {"lane_id": "EVIDENCE_CUSTODY", "applicability": "APPLICABLE",
             "objective": "Prove snapshots are derived accelerators", "obligations": [
                {"obligation_id": "obligation.snapshot", "criterion_id": "TSS.I12",
                 "predicate_id": "predicate.snapshot-derived", "direct_check_ids": ["test_resealed_snapshot_refused"],
                 "minimum_independence": "BUILDER", "required_method": "REPLAY",
                 "required_depth": "FOCUSED", "required_coverage": "REPRESENTATIVE",
                 "expected_status": "PASS"}]},
        ])


def evidence_sources(review):
    subject = review["instance_configuration"]["subject_root"]
    records = [build_review_tool_check(check_id=check_id, subject_root=subject,
        producer_artifact_root=r(check_id + ".producer"), command_id="test." + check_id,
        input_roots=[subject], environment_roots=[r("environment")], execution_ordinal=0,
        predecessor_execution_root=None, exit_code=0,
        semantic_output_root=r(check_id + ".result"))
        for check_id in ("test_no_authority_cell", "test_resealed_snapshot_refused")]
    return sorted(({"source_kind": "TOOL_CHECK", "record": record}
                   for record in records), key=lambda row: row["record"]["record_root"])


def evidence_catalog(review):
    return build_review_evidence_catalog(
        subject_root=review["instance_configuration"]["subject_root"],
        sources=evidence_sources(review))


def review_pass(review, catalog, pass_id="pass.1", new_count=0):
    roots = {row["check_id"]: row["evidence_root"] for row in catalog["entries"]}
    return {"pass_id": pass_id, "plan_root": review["review_plan_root"],
            "subject_root": review["instance_configuration"]["subject_root"],
            "reviewer_root": r(pass_id + ".reviewer"), "independence": "BUILDER",
            "new_actionable_finding_count": new_count,
            "observations": [
                {"obligation_id": "obligation.matrix", "predicate_id": "predicate.no-authority",
                 "check_id": "test_no_authority_cell", "status": "PASS", "evidence_roots": [roots["test_no_authority_cell"]],
                 "counterevidence_roots": [], "notes": "The no-authority predicate was checked directly."},
                {"obligation_id": "obligation.snapshot", "predicate_id": "predicate.snapshot-derived",
                 "check_id": "test_resealed_snapshot_refused", "status": "PASS", "evidence_roots": [roots["test_resealed_snapshot_refused"]],
                 "counterevidence_roots": [], "notes": "A resealed divergent snapshot was refused."},
            ]}


def test_typed_review_saturates_only_after_declared_quiet_window():
    review = plan()
    catalog = evidence_catalog(review)
    result = evaluate_typed_review(plan=review, expected_plan_root=review["review_plan_root"],
        passes=[review_pass(review, catalog, "pass.1"), review_pass(review, catalog, "pass.2")], findings=[],
        evidence_catalog=catalog, evidence_sources=evidence_sources(review),
        expected_evidence_catalog_root=catalog["catalog_root"])
    assert result["saturation_status"] == "CONSTRUCTION_SATURATED_FOR_DECLARED_SCOPE"
    assert "NO_CLAIM_OF_BUG_ABSENCE" in result["saturation_nonclaims"]
    assert result["review_grants_authority"] is False
    assert "TYPED_REVIEW_DISCIPLINE" in result["agent_context"]["selected_rule_ids"]
    assert result["agent_context"]["context_is_evidence"] is False


def test_typed_review_refuses_proxy_predicate():
    review = plan(); catalog = evidence_catalog(review); pass_record = review_pass(review, catalog)
    pass_record["observations"][0]["predicate_id"] = "predicate.withdrawal-preserved"
    with pytest.raises(Refusal, match="TYPED_REVIEW_PROXY_PREDICATE_REFUSED"):
        evaluate_typed_review(plan=review, expected_plan_root=review["review_plan_root"], passes=[pass_record], findings=[],
                              evidence_catalog=catalog, evidence_sources=evidence_sources(review),
                              expected_evidence_catalog_root=catalog["catalog_root"])


def test_open_finding_prevents_saturation():
    review = plan()
    catalog = evidence_catalog(review)
    finding = build_typed_review_finding(finding_id="finding.proxy", plan_root=review["review_plan_root"],
        subject_root=review["instance_configuration"]["subject_root"], obligation_id="obligation.matrix",
        severity="LOW", status="OPEN", summary="A proxy check was cited for a distinct invariant.",
        evidence_roots=[r("finding-evidence")], counterevidence_roots=[])
    result = evaluate_typed_review(plan=review, expected_plan_root=review["review_plan_root"],
        passes=[review_pass(review, catalog, "pass.1"), review_pass(review, catalog, "pass.2")], findings=[finding],
        evidence_catalog=catalog, evidence_sources=evidence_sources(review),
        expected_evidence_catalog_root=catalog["catalog_root"])
    assert result["saturation_status"] == "CONTINUE"
    assert result["reason_code"] == "OPEN_FINDINGS_REMAIN"


def test_missing_obligation_is_unknown_and_cannot_saturate():
    review = plan(); catalog = evidence_catalog(review); pass_record = review_pass(review, catalog)
    pass_record["observations"] = pass_record["observations"][:1]
    result = evaluate_typed_review(plan=review, expected_plan_root=review["review_plan_root"], passes=[pass_record], findings=[],
        evidence_catalog=catalog, evidence_sources=evidence_sources(review),
        expected_evidence_catalog_root=catalog["catalog_root"])
    assert result["saturation_status"] == "CONTINUE"
    assert {row["obligation_id"]: row["status"] for row in result["required_obligation_results"]}["obligation.snapshot"] == "UNKNOWN"


def test_typed_review_refuses_resealed_plan_denominator_without_expected_root():
    review = plan()
    catalog = evidence_catalog(review)
    request = {key: deepcopy(review[key]) for key in ("review_id", "specification", "cm1", "cm2",
               "instance_configuration", "predecessor_review_root", "lanes")}
    request["lanes"] = request["lanes"][:1]
    retained = {row["obligation_id"] for row in request["lanes"][0]["obligations"]}
    request["cm1"]["required_lane_ids"] = [request["lanes"][0]["lane_id"]]
    request["cm1"]["required_obligation_ids"] = sorted(retained)
    request["cm2"]["lane_order"] = [request["lanes"][0]["lane_id"]]
    resealed = build_typed_review_plan(**request)
    with pytest.raises(Refusal, match="TYPED_REVIEW_EXPECTED_PLAN_ROOT_MISMATCH"):
        evaluate_typed_review(plan=resealed, expected_plan_root=review["review_plan_root"],
                              passes=[review_pass(resealed, catalog)], findings=[], evidence_catalog=catalog,
                              evidence_sources=evidence_sources(review),
                              expected_evidence_catalog_root=catalog["catalog_root"])
