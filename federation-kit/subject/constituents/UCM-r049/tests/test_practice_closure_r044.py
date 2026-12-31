from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from uclop.canonical import Refusal, root
from ucm.pippi_global import BOUNDARY
from ucm.operator_controls import (require_exact_refusal, verify_closed_tree,
                                   verify_no_python_bytecode_residue)
from ucm.practice_registry import build_practice_registry, explain_practice
from ucm.program_graph import build_program_graph, project_program_graph
from ucm.projection_status import (build_program_status, validate_program_status,
                                   validate_status_successor)
from ucm.review_anchors import (build_review_closure_anchors,
                                validate_review_closure_anchors)
from ucm.review_evidence import (build_review_evidence_catalog,
                                 rederive_review_evidence_catalog)


def r(label):
    return root(label)


def focused_receipt(subject, check_id):
    body = {
        "schema": "mosaic.ucm.focused-qualification.v0.1",
        "engineering_revision": "r044", "status": "PASS",
        "subject_denominator_root": subject,
        "dependency_denominator_root": r("dependencies"),
        "full_release_qualification": False,
        "test_count": 1, "failures": 0, "errors": 0, "skips": 0,
        "test_ids": [check_id], **BOUNDARY,
    }
    return {**body, "qualification_root": root(body)}


def graph_fixture(subject, receipt):
    sources = [{"source_kind": "FOCUSED_QUALIFICATION", "record": receipt}]
    catalog = build_review_evidence_catalog(subject_root=subject, sources=sources)
    check_id = receipt["test_ids"][0]
    nodes = [
        {"node_id": "goal.r044", "kind": "GOAL", "title": "Complete r044", "status": "ACTIVE",
         "acceptance_predicate_id": None, "direct_check_id": None, "evidence_roots": [],
         "priority": 100, "risk_reduction": 100, "unblock_value": 100,
         "estimated_cost": 10, "reason_codes": ["OPERATOR_PENDING"]},
        {"node_id": "case.r044", "kind": "ACCEPTANCE_CASE", "title": "External anchors hold",
         "status": "CLOSED", "acceptance_predicate_id": "predicate.external-anchors",
         "direct_check_id": check_id, "evidence_roots": [receipt["qualification_root"]],
         "priority": 90, "risk_reduction": 90, "unblock_value": 90,
         "estimated_cost": 3, "reason_codes": ["DIRECT_CHECK_PASS"]},
        {"node_id": "work.operator", "kind": "WORK_UNIT", "title": "Run operator court",
         "status": "READY", "acceptance_predicate_id": None, "direct_check_id": None,
         "evidence_roots": [], "priority": 80, "risk_reduction": 80,
         "unblock_value": 80, "estimated_cost": 3, "reason_codes": ["USER_OPERATION_PENDING"]},
    ]
    graph = build_program_graph(
        graph_id="ucm.practice-closure-r044",
        specification={"objective": "Close r043 review findings without collapsing status axes",
                       "outcome_ids": ["outcome.r044.focused-qualified"]},
        cm1={"required_acceptance_case_ids": ["case.r044"],
             "closure_requires_evidence": True, "prerequisite_acyclic": True,
             "unknown_status_fails_closed": True},
        cm2={"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
             "tie_break": "NODE_ID_ASCENDING"},
        instance_configuration={"project_root": r("project"), "subject_root": subject,
             "journal_head_root": r("journal"), "standards_root": r("standards"),
             "owner_role_ids": ["role.governor"], "environment_roots": [r("env")],
             "budget": {"maximum_active_work": 1, "maximum_estimated_cost": 100},
             "review_evidence_catalog": catalog, "review_evidence_sources": sources,
             "expected_review_evidence_catalog_root": catalog["catalog_root"]},
        predecessor_graph_root=None, nodes=nodes,
        edges=[{"edge_id": "edge.goal.case", "kind": "REFINES_AND",
                "source_id": "goal.r044", "target_id": "case.r044", "evidence_root": None}])
    return graph, catalog, sources


class PracticeClosureR044Tests(unittest.TestCase):
    def test_external_anchor_set_refuses_coordinated_receipt_catalog_graph_swap(self):
        subject = r("subject")
        receipt = focused_receipt(subject, self.id())
        graph, catalog, sources = graph_fixture(subject, receipt)
        status = build_program_status(
            program_root=r("program"), subject_root=subject, predecessor_status_root=None,
            axes={"construction": "PASS", "focused_qualification": "PASS",
                  "operator_tier1": "NOT_RUN", "independent_review": "NOT_PERFORMED",
                  "release_qualification": "NOT_RUN", "publication": "NOT_PROPOSED",
                  "overall_goal": "ACTIVE"},
            evidence_roots={axis: [] for axis in (
                "construction", "focused_qualification", "operator_tier1",
                "independent_review", "release_qualification", "publication", "overall_goal")},
            next_boundary="USER_RUN_OPERATOR_TIER1")
        anchors = build_review_closure_anchors(
            subject_root=subject, qualification_root=receipt["qualification_root"],
            evidence_catalog_root=catalog["catalog_root"],
            evidence_source_roots=[receipt["qualification_root"]],
            review_plan_root=r("plan"), program_graph_root=graph["graph_root"],
            program_status_root=status["status_root"])
        self.assertEqual(validate_review_closure_anchors(
            anchors, expected_anchor_root=anchors["anchor_root"]), anchors)
        project_program_graph(
            graph, anchors["program_graph_root"],
            expected_review_evidence_catalog_root=anchors["evidence_catalog_root"],
            expected_subject_root=anchors["subject_root"])
        swapped_receipt = focused_receipt(subject, "replacement.check")
        swapped_sources = [{"source_kind": "FOCUSED_QUALIFICATION", "record": swapped_receipt}]
        swapped_catalog = build_review_evidence_catalog(subject_root=subject, sources=swapped_sources)
        swapped_graph = deepcopy(graph)
        swapped_graph["instance_configuration"]["review_evidence_catalog"] = swapped_catalog
        swapped_graph["instance_configuration"]["review_evidence_sources"] = swapped_sources
        swapped_graph["instance_configuration"]["expected_review_evidence_catalog_root"] = swapped_catalog["catalog_root"]
        swapped_case = next(row for row in swapped_graph["nodes"]
                            if row["node_id"] == "case.r044")
        swapped_case["direct_check_id"] = "replacement.check"
        swapped_case["evidence_roots"] = [swapped_receipt["qualification_root"]]
        graph_body = {key: value for key, value in swapped_graph.items() if key != "graph_root"}
        swapped_graph["graph_root"] = root(graph_body)
        with self.assertRaisesRegex(Refusal, "PROGRAM_GRAPH_EXPECTED_ROOT_MISMATCH"):
            project_program_graph(
                swapped_graph, anchors["program_graph_root"],
                expected_review_evidence_catalog_root=anchors["evidence_catalog_root"],
                expected_subject_root=anchors["subject_root"])

    def test_focused_receipt_is_rederived_and_never_claims_full_release(self):
        subject = r("focused-subject")
        receipt = focused_receipt(subject, self.id())
        sources = [{"source_kind": "FOCUSED_QUALIFICATION", "record": receipt}]
        catalog = build_review_evidence_catalog(subject_root=subject, sources=sources)
        self.assertEqual(rederive_review_evidence_catalog(
            catalog=catalog, sources=sources,
            expected_catalog_root=catalog["catalog_root"],
            expected_subject_root=subject), catalog)
        self.assertFalse(receipt["full_release_qualification"])

    def test_program_status_keeps_axes_separate_and_successors_append_only(self):
        axes = {"construction": "PASS", "focused_qualification": "PASS",
                "operator_tier1": "NOT_RUN", "independent_review": "NOT_PERFORMED",
                "release_qualification": "NOT_RUN", "publication": "NOT_PROPOSED",
                "overall_goal": "ACTIVE"}
        evidence = {axis: [] for axis in axes}
        first = build_program_status(program_root=r("program"), subject_root=r("subject"),
            predecessor_status_root=None, axes=axes, evidence_roots=evidence,
            next_boundary="USER_RUN_OPERATOR_TIER1")
        self.assertEqual(validate_program_status(
            first, expected_status_root=first["status_root"],
            expected_program_root=r("program"), expected_subject_root=r("subject")), first)
        next_axes = dict(axes); next_axes["operator_tier1"] = "PASS_USER_RUN"
        second = build_program_status(program_root=r("program"), subject_root=r("subject"),
            predecessor_status_root=first["status_root"], axes=next_axes,
            evidence_roots=evidence, next_boundary="INDEPENDENT_REVIEW")
        self.assertEqual(validate_status_successor(
            predecessor=first, successor=second,
            expected_predecessor_root=first["status_root"],
            expected_successor_root=second["status_root"]), second)
        bad = dict(next_axes); bad["overall_goal"] = "CLOSED"
        with self.assertRaisesRegex(Refusal, "PROGRAM_STATUS_GOAL_CLOSURE_UNPROVEN"):
            build_program_status(program_root=r("program"), subject_root=r("subject"),
                predecessor_status_root=first["status_root"], axes=bad,
                evidence_roots=evidence, next_boundary="DONE")

    def test_operator_controls_verify_real_custody_and_exact_refusal_code(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw); payload = b"bounded operator input\n"
            (base / "payload.txt").write_bytes(payload)
            body = {"schema": "test.operator-kit.v0.1",
                    "members": [{"path": "payload.txt",
                                 "sha256": hashlib.sha256(payload).hexdigest(),
                                 "bytes": len(payload)}], "member_count": 1}
            manifest = {**body, "manifest_root": root(body)}
            (base / "KIT-MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            control = verify_closed_tree(tree_root=base, manifest=manifest)
            self.assertEqual(control["status"], "PASS")
            (base / "payload.txt").write_bytes(b"mutated")
            with self.assertRaisesRegex(Refusal, "OPERATOR_CONTROL_MEMBER_HASH_MISMATCH"):
                verify_closed_tree(tree_root=base, manifest=manifest)
        refusal = require_exact_refusal(
            lambda: project_program_graph(graph_fixture(r("s"), focused_receipt(
                r("s"), "check"))[0], r("wrong")),
            expected_code="PROGRAM_GRAPH_EXPECTED_ROOT_MISMATCH")
        self.assertEqual(refusal["observed_code"], "PROGRAM_GRAPH_EXPECTED_ROOT_MISMATCH")

    def test_operator_bytecode_residue_is_directly_observed_and_refused(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            self.assertEqual(
                verify_no_python_bytecode_residue(tree_root=base)["status"], "PASS")
            cache = base / "src" / "ucm" / "__pycache__"
            cache.mkdir(parents=True)
            (cache / "subject.cpython-312.pyc").write_bytes(b"runtime residue")
            with self.assertRaisesRegex(Refusal, "OPERATOR_CONTROL_BYTECODE_RESIDUE"):
                verify_no_python_bytecode_residue(tree_root=base)

    def test_projection_status_coherence_practice_is_typed_and_historically_grounded(self):
        registry = build_practice_registry()
        by_id = {row["practice_id"]: row for row in registry["practices"]}
        practice = by_id["PROJECTION_STATUS_COHERENCE"]
        self.assertEqual(practice["instance_configuration"]["historical_finding_ids"],
                         ["R42-02", "R43-04"])
        self.assertIn("STATUS_AXES_EXPLICIT", practice["cm1"]["invariant_ids"])
        explanation = explain_practice(practice_id="PROJECTION_STATUS_COHERENCE")
        self.assertFalse(explanation["agent_context"]["context_is_authority"])


if __name__ == "__main__":
    unittest.main()
