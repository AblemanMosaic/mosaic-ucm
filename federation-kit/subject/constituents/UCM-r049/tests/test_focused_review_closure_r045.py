from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import unittest

from uclop.canonical import Refusal, root
from ucm.focused_qualification import (
    build_focused_diagnostics,
    build_focused_qualification,
    verify_focused_denominator,
)
from ucm.operator_controls import build_operator_case_result, validate_operator_case_result
from ucm.pippi_dashboard import project_dashboard_program_graph
from ucm.pippi_global import BOUNDARY
from ucm.practice_registry import build_practice_registry
from ucm.program_graph import build_program_graph, project_program_graph
from ucm.review_evidence import build_review_evidence_catalog, build_review_tool_check
from ucm.review_anchors import build_review_closure_anchors
from ucm.review_verdicts import build_review_verdict_axes, validate_review_verdict_axes


def r(label):
    return root(label)


def semantic_receipt(subject="subject"):
    return build_focused_qualification(
        version="v0.1", engineering_revision="r045",
        subject_denominator_root=r(subject),
        dependency_denominator_root=r("dependency"),
        test_outcomes=[{"test_id": "tests.case.one", "outcome": "PASS"}],
        generator_checks=[{"check_id": "program-check", "result_code": "PASS"}],
    )


def graph_fixture():
    subject = r("subject")
    check = build_review_tool_check(
        check_id="tests.case.one", subject_root=subject,
        producer_artifact_root=r("producer"), command_id="test.case-one",
        input_roots=[subject], environment_roots=[r("environment")], execution_ordinal=0,
        predecessor_execution_root=None, exit_code=0, semantic_output_root=r("result"))
    sources = [{"source_kind": "TOOL_CHECK", "record": check}]
    catalog = build_review_evidence_catalog(subject_root=subject, sources=sources)
    graph = build_program_graph(
        graph_id="ucm.r045.focused-review",
        specification={"objective": "Close the focused review boundary",
                       "outcome_ids": ["outcome.r045.focused"]},
        cm1={"required_acceptance_case_ids": ["case.focused"],
             "closure_requires_evidence": True, "prerequisite_acyclic": True,
             "unknown_status_fails_closed": True},
        cm2={"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
             "tie_break": "NODE_ID_ASCENDING"},
        instance_configuration={
            "project_root": r("project"), "subject_root": subject,
            "journal_head_root": r("journal"), "standards_root": r("standards"),
            "owner_role_ids": ["role.governor"], "environment_roots": [r("environment")],
            "budget": {"maximum_active_work": 1, "maximum_estimated_cost": 100},
            "review_evidence_catalog": catalog, "review_evidence_sources": sources,
            "expected_review_evidence_catalog_root": catalog["catalog_root"],
        },
        predecessor_graph_root=None,
        nodes=[
            {"node_id": "goal.r045", "kind": "GOAL", "title": "Close r045", "status": "ACTIVE",
             "acceptance_predicate_id": None, "direct_check_id": None, "evidence_roots": [],
             "priority": 100, "risk_reduction": 100, "unblock_value": 100,
             "estimated_cost": 10, "reason_codes": ["INDEPENDENT_REVIEW_PENDING"]},
            {"node_id": "case.focused", "kind": "ACCEPTANCE_CASE", "title": "Focused boundary",
             "status": "CLOSED", "acceptance_predicate_id": "predicate.focused",
             "direct_check_id": "tests.case.one", "evidence_roots": [check["record_root"]],
             "priority": 90, "risk_reduction": 90, "unblock_value": 90,
             "estimated_cost": 3, "reason_codes": ["DIRECT_CHECK_PASS"]},
            {"node_id": "work.independent", "kind": "WORK_UNIT", "title": "Independent review",
             "status": "READY", "acceptance_predicate_id": None, "direct_check_id": None,
             "evidence_roots": [], "priority": 80, "risk_reduction": 80,
             "unblock_value": 80, "estimated_cost": 3,
             "reason_codes": ["INDEPENDENT_REVIEW_PENDING"]},
        ],
        edges=[{"edge_id": "edge.goal.case", "kind": "REFINES_AND",
                "source_id": "goal.r045", "target_id": "case.focused", "evidence_root": None}],
    )
    anchors = build_review_closure_anchors(
        subject_root=subject, qualification_root=r("qualification"),
        evidence_catalog_root=catalog["catalog_root"],
        evidence_source_roots=catalog["source_roots"],
        review_plan_root=r("review-plan"), program_graph_root=graph["graph_root"],
        program_status_root=r("program-status"))
    return graph, anchors


class FocusedReviewClosureR045Tests(unittest.TestCase):
    def test_dependency_denominator_refuses_resealed_shrink_against_external_root(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            (base / "qualifier.py").write_bytes(b"qualifier\n")
            (base / "test.py").write_bytes(b"test\n")
            members = []
            for name in ("qualifier.py", "test.py"):
                payload = (base / name).read_bytes()
                members.append({"path": name, "bytes": len(payload),
                                "sha256": hashlib.sha256(payload).hexdigest()})
            body = {"schema": "test.denominator.v1", "members": members,
                    "member_count": len(members), **BOUNDARY}
            record = {**body, "denominator_root": root(body)}
            self.assertEqual(verify_focused_denominator(
                tree_root=base, record=record, root_field="denominator_root",
                expected_root=record["denominator_root"],
                required_paths=["qualifier.py", "test.py"])["status"], "PASS")
            shrunk_body = {**body, "members": members[:1], "member_count": 1}
            shrunk = {**shrunk_body, "denominator_root": root(shrunk_body)}
            with self.assertRaisesRegex(Refusal, "FOCUSED_DENOMINATOR_EXPECTED_ROOT_MISMATCH"):
                verify_focused_denominator(
                    tree_root=base, record=shrunk, root_field="denominator_root",
                    expected_root=record["denominator_root"],
                    required_paths=["qualifier.py", "test.py"])

    def test_timing_changes_diagnostics_but_not_semantic_qualification_root(self):
        first = semantic_receipt()
        second = semantic_receipt()
        self.assertEqual(first["qualification_root"], second["qualification_root"])
        common = {"observation_id": "focused-tests", "exit_code": 0,
                  "stdout_sha256": r("stdout"), "stderr_sha256": r("stderr")}
        d1 = build_focused_diagnostics(
            qualification_root=first["qualification_root"],
            observations=[{**common, "elapsed_ms": 11}])
        d2 = build_focused_diagnostics(
            qualification_root=first["qualification_root"],
            observations=[{**common, "elapsed_ms": 29}])
        self.assertNotEqual(d1["diagnostic_root"], d2["diagnostic_root"])

    def test_focused_receipt_cannot_launder_itself_as_full_release(self):
        subject = r("subject")
        receipt = semantic_receipt()
        good = build_review_evidence_catalog(
            subject_root=subject,
            sources=[{"source_kind": "FOCUSED_QUALIFICATION", "record": receipt}])
        self.assertEqual(good["subject_root"], subject)
        bad = deepcopy(receipt)
        bad["full_release_qualification"] = True
        body = {key: value for key, value in bad.items() if key != "qualification_root"}
        bad["qualification_root"] = root(body)
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_CHECK_DENOMINATOR_INVALID"):
            build_review_evidence_catalog(
                subject_root=subject,
                sources=[{"source_kind": "FOCUSED_QUALIFICATION", "record": bad}])

    def test_program_projection_labels_unanchored_and_refuses_partial_anchors(self):
        graph, anchors = graph_fixture()
        unanchored = project_program_graph(graph, graph["graph_root"])
        self.assertEqual(unanchored["anchor_status"], "UNANCHORED_INFORMATIONAL")
        self.assertFalse(unanchored["closure_claim_permitted"])
        with self.assertRaisesRegex(Refusal, "PROGRAM_GRAPH_PARTIAL_ANCHOR_SET"):
            project_program_graph(
                graph, graph["graph_root"],
                expected_subject_root=anchors["subject_root"])
        anchored = project_program_graph(
            graph, anchors["program_graph_root"],
            expected_subject_root=anchors["subject_root"],
            expected_review_evidence_catalog_root=anchors["evidence_catalog_root"])
        self.assertEqual(anchored["anchor_status"], "EXTERNAL_ANCHORED")
        self.assertTrue(anchored["closure_claim_permitted"])

    def test_dashboard_uses_external_anchors_or_labels_informational_projection(self):
        graph, anchors = graph_fixture()
        self.assertEqual(project_dashboard_program_graph(
            graph, None)["anchor_status"], "UNANCHORED_INFORMATIONAL")
        self.assertEqual(project_dashboard_program_graph(
            graph, anchors)["anchor_status"], "UNANCHORED_INFORMATIONAL")
        self.assertEqual(project_dashboard_program_graph(
            graph, anchors, expected_anchor_root=anchors["anchor_root"])["anchor_status"],
            "EXTERNAL_ANCHORED")
        swapped = dict(anchors); swapped["subject_root"] = r("other-subject")
        swapped_body = {key: value for key, value in swapped.items() if key != "anchor_root"}
        swapped["anchor_root"] = root(swapped_body)
        with self.assertRaisesRegex(Refusal, "REVIEW_ANCHOR_SET_INVALID"):
            project_dashboard_program_graph(
                graph, swapped, expected_anchor_root=anchors["anchor_root"])

    def test_focused_and_full_release_verdict_axes_are_distinct(self):
        verdict = build_review_verdict_axes(
            focused_subject_root=r("subject"), focused_outcome="PASS",
            focused_evidence_roots=[r("focused-evidence")],
            full_release_root=None, full_release_outcome="NOT_IN_DENOMINATOR",
            full_release_evidence_roots=[])
        self.assertEqual(validate_review_verdict_axes(
            verdict, expected_verdict_root=verdict["verdict_root"],
            expected_focused_subject_root=r("subject")), verdict)
        with self.assertRaisesRegex(Refusal, "REVIEW_RELEASE_DENOMINATOR_CONTRADICTION"):
            build_review_verdict_axes(
                focused_subject_root=r("subject"), focused_outcome="PASS",
                focused_evidence_roots=[], full_release_root=r("release"),
                full_release_outcome="NOT_IN_DENOMINATOR",
                full_release_evidence_roots=[])

    def test_successor_operator_case_records_exact_refusal_codes(self):
        record = build_operator_case_result(
            case_id="ANCHOR-OMISSION", status="PASS",
            expected_code="PROGRAM_GRAPH_PARTIAL_ANCHOR_SET",
            observed_code="PROGRAM_GRAPH_PARTIAL_ANCHOR_SET",
            evidence_root=r("refusal-control"))
        self.assertEqual(validate_operator_case_result(record), record)
        with self.assertRaisesRegex(Refusal, "OPERATOR_CASE_REFUSAL_CODE_MISMATCH"):
            build_operator_case_result(
                case_id="ANCHOR-OMISSION", status="PASS",
                expected_code="PROGRAM_GRAPH_PARTIAL_ANCHOR_SET",
                observed_code="WRONG_CODE", evidence_root=r("refusal-control"))

    def test_practice_registry_institutionalizes_semantic_receipt_determinism(self):
        registry = build_practice_registry()
        by_id = {row["practice_id"]: row for row in registry["practices"]}
        practice = by_id["SEMANTIC_RECEIPT_DETERMINISM"]
        self.assertEqual(practice["instance_configuration"]["historical_finding_ids"],
                         ["R44-06"])
        self.assertIn("VOLATILE_DIAGNOSTICS_SEPARATELY_BOUND",
                      practice["cm1"]["invariant_ids"])


if __name__ == "__main__":
    unittest.main()
