from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from uclop.canonical import Refusal, root
from ucm.capabilities import invoke
from ucm.pippi_dashboard import load_project_program_review, project_dashboard_program_graph
from ucm.review_anchors import build_review_closure_anchors, validate_review_closure_anchors


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "campaign/review-convergence-r049"


def load(name):
    return json.loads((CAMPAIGN / name).read_text(encoding="utf-8"))


def current_anchors():
    graph = load("PROGRAM-GRAPH.json")
    catalog = load("REVIEW-EVIDENCE-CATALOG.json")
    plan = load("TYPED-REVIEW-PLAN.json")
    status = load("CAMPAIGN-FINAL-STATUS.json")
    evaluation = load("REVIEW-CONVERGENCE-EVALUATION.json")
    return build_review_closure_anchors(
        subject_root=status["subject_root"],
        qualification_root=evaluation["evaluation_root"],
        evidence_catalog_root=catalog["catalog_root"],
        evidence_source_roots=catalog["source_roots"],
        review_plan_root=plan["review_plan_root"],
        program_graph_root=graph["graph_root"],
        program_status_root=status["campaign_status_root"])


class ReviewConvergenceR049IntegrationTests(unittest.TestCase):
    def test_active_generated_contracts_match_live_registry(self):
        environment = dict(os.environ)
        environment["PYTHONPATH"] = str(ROOT / "src")
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        completed = subprocess.run(
            [sys.executable, "-B", "tools/check_active_generated_contracts.py"],
            cwd=ROOT, env=environment, capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_dashboard_discovers_convergence_campaign(self):
        projection = load_project_program_review(ROOT)
        self.assertTrue(projection["folder"].endswith("review-convergence-r049"))
        self.assertEqual(projection["status"], "UNANCHORED_INFORMATIONAL")
        self.assertFalse(projection["projection"]["closure_claim_permitted"])
        self.assertEqual(projection["final_status"]["phase"], "FREEZE_READY")
        self.assertTrue(projection["final_status"]["freeze_eligible"])

    def test_dashboard_requires_expected_anchor_root_from_consumer(self):
        graph = load("PROGRAM-GRAPH.json")
        anchors = current_anchors()
        self.assertEqual(project_dashboard_program_graph(
            graph, anchors)["anchor_status"], "UNANCHORED_INFORMATIONAL")
        anchored = project_dashboard_program_graph(
            graph, anchors, expected_anchor_root=anchors["anchor_root"])
        self.assertEqual(anchored["anchor_status"], "EXTERNAL_ANCHORED")
        swapped = deepcopy(anchors)
        swapped["subject_root"] = root("foreign-subject")
        body = {key: value for key, value in swapped.items() if key != "anchor_root"}
        swapped["anchor_root"] = root(body)
        with self.assertRaisesRegex(Refusal, "REVIEW_ANCHOR_SET_INVALID"):
            project_dashboard_program_graph(
                graph, swapped, expected_anchor_root=anchors["anchor_root"])

    def test_court_consumer_validates_complete_anchor_set_against_external_root(self):
        anchors = current_anchors()
        self.assertEqual(validate_review_closure_anchors(
            anchors, expected_anchor_root=anchors["anchor_root"]), anchors)
        swapped = deepcopy(anchors)
        swapped["program_graph_root"] = root("foreign-graph")
        body = {key: value for key, value in swapped.items() if key != "anchor_root"}
        swapped["anchor_root"] = root(body)
        with self.assertRaisesRegex(Refusal, "REVIEW_ANCHOR_SET_INVALID"):
            validate_review_closure_anchors(
                swapped, expected_anchor_root=anchors["anchor_root"])

    def test_anchored_program_graph_is_public_abi_surface(self):
        graph = load("PROGRAM-GRAPH.json")
        anchors = current_anchors()
        projected = invoke({"schema": "mosaic.ucm.request.v0.1",
            "surface": "PROJECT_ANCHORED_PROGRAM_GRAPH", "request_id": "test.anchored",
            "payload": {"graph": graph, "expected_graph_root": anchors["program_graph_root"],
                "expected_subject_root": anchors["subject_root"],
                "expected_review_evidence_catalog_root": anchors["evidence_catalog_root"]}})
        self.assertEqual(projected["result"]["anchor_status"], "EXTERNAL_ANCHORED")

    def test_operator_builder_emits_pinned_double_click_consumer_boundary(self):
        sys.path.insert(0, str(ROOT / "tools"))
        from build_review_convergence_r049_operator_kit import build
        with tempfile.TemporaryDirectory() as raw:
            output = Path(raw) / "delivery"
            result = build(output)
            self.assertEqual(result["status"], "PASS")
            handoff = output / "handoff"
            self.assertTrue((handoff / "RUN.cmd").is_file())
            self.assertTrue((handoff / "RUN.ps1").is_file())
            start = json.loads((handoff / "START-HERE.json").read_text(encoding="utf-8"))
            kit = handoff / start["operator_kit"]
            self.assertTrue(kit.is_file())
            self.assertEqual(hashlib.sha256(kit.read_bytes()).hexdigest(),
                             start["operator_kit_sha256"])
            boundary = json.loads((output / "EXACT-ARTIFACT-BOUNDARY.json").read_text(encoding="utf-8"))
            self.assertEqual(set(boundary["runner_required_paths"]),
                             {"RUN.cmd", "RUN.ps1", "START-HERE.json",
                              "UCM-r049-REVIEW-CONVERGENCE-OPERATOR-KIT.zip"})


if __name__ == "__main__":
    unittest.main()
