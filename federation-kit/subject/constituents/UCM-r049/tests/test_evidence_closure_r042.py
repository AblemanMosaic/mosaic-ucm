from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from uclop.canonical import Refusal, root
from ucm.pippi_global import BOUNDARY
from ucm.program_graph import build_program_graph
from ucm.review_evidence import build_review_evidence_catalog
from ucm.temporal_state import run_temporal_demonstration_suite
from ucm.typed_review import build_typed_review_plan, evaluate_typed_review


ROOT = Path(__file__).resolve().parents[1]


def sealed(body: dict) -> dict:
    return {**body, "root": root(body)}


def qualification(subject_root: str, check_ids: list[str]) -> dict:
    return sealed({
        "schema": "mosaic.ucm.public-release-qualification.v0.1",
        "status": "PASS", "source_manifest_root": subject_root,
        "test_count": len(check_ids), "failures": 0, "errors": 0, "skips": 0,
        "test_ids": sorted(check_ids), **BOUNDARY,
    })


def plan(subject_root: str, *, minimum_independence: str = "BUILDER") -> dict:
    return build_typed_review_plan(
        review_id="review.r042.evidence-closure",
        specification={"objective": "Resolve closure evidence exactly", "subject_class": "UCM_R042"},
        cm1={"required_lane_ids": ["EVIDENCE_CUSTODY"],
             "required_obligation_ids": ["obligation.exact-referent"],
             "closure_requires_direct_predicate": True, "counterevidence_preserved": True,
             "unknown_fails_closed": True},
        cm2={"lane_order": ["EVIDENCE_CUSTODY"], "quiet_pass_window": 1,
             "severity_order": ["CRITICAL", "HIGH", "MED", "LOW", "INFO"]},
        instance_configuration={"subject_root": subject_root, "artifact_roots": [root("artifact")],
             "scope_roots": [root("scope")], "reviewer_role_roots": [root("reviewer")],
             "environment_roots": [root("environment")], "tool_roots": [root("tool")],
             "budget": {"maximum_passes": 2, "maximum_observations": 4}},
        predecessor_review_root=None,
        lanes=[{"lane_id": "EVIDENCE_CUSTODY", "applicability": "APPLICABLE",
                "objective": "Resolve the exact receipt check and evidence root",
                "obligations": [{"obligation_id": "obligation.exact-referent",
                    "criterion_id": "R41-01", "predicate_id": "predicate.exact-referent",
                    "direct_check_ids": ["tests.test_evidence_closure_r042.Example.test_exact"],
                    "minimum_independence": minimum_independence, "required_method": "RECOMPUTE",
                    "required_depth": "COMPREHENSIVE",
                    "required_coverage": "EXHAUSTIVE_DECLARED_DENOMINATOR",
                    "expected_status": "PASS"}]}])


def review_pass(review: dict, evidence_root: str) -> dict:
    return {"pass_id": "pass.r042.1", "plan_root": review["review_plan_root"],
            "subject_root": review["instance_configuration"]["subject_root"],
            "reviewer_root": root("builder-reviewer"), "independence": "BUILDER",
            "new_actionable_finding_count": 0,
            "observations": [{"obligation_id": "obligation.exact-referent",
                "predicate_id": "predicate.exact-referent",
                "check_id": "tests.test_evidence_closure_r042.Example.test_exact",
                "status": "PASS", "evidence_roots": [evidence_root],
                "counterevidence_roots": [], "notes": "Exact receipt referent resolved."}]}


class EvidenceClosureR042Tests(unittest.TestCase):
    def test_catalog_derives_builder_independence_and_exact_receipt_checks(self):
        subject = root("r042-subject")
        receipt = qualification(subject, ["tests.test_evidence_closure_r042.Example.test_exact"])
        sources = [{"source_kind": "PUBLIC_QUALIFICATION", "record": receipt}]
        catalog = build_review_evidence_catalog(
            subject_root=subject, sources=sources)
        self.assertEqual(catalog["entries"], [{
            "check_id": "tests.test_evidence_closure_r042.Example.test_exact",
            "status": "PASS", "independence": "BUILDER",
            "evidence_root": receipt["root"], "source_kind": "PUBLIC_QUALIFICATION"}])
        with self.assertRaisesRegex(Refusal, "UNKNOWN_FIELD"):
            build_review_evidence_catalog(subject_root=subject, sources=[{
                "source_kind": "PUBLIC_QUALIFICATION", "independence": "INDEPENDENT",
                "record": receipt}])

    def test_typed_review_refuses_wrong_evidence_and_insufficient_independence(self):
        subject = root("r042-subject")
        receipt = qualification(subject, ["tests.test_evidence_closure_r042.Example.test_exact"])
        sources = [{"source_kind": "PUBLIC_QUALIFICATION", "record": receipt}]
        catalog = build_review_evidence_catalog(
            subject_root=subject, sources=sources)
        review = plan(subject)
        bad = review_pass(review, root("wrong-evidence"))
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_ROOT_UNRESOLVED"):
            evaluate_typed_review(plan=review, expected_plan_root=review["review_plan_root"],
                passes=[bad], findings=[], evidence_catalog=catalog, evidence_sources=sources,
                expected_evidence_catalog_root=catalog["catalog_root"])
        operator_required = plan(subject, minimum_independence="OPERATOR")
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_INDEPENDENCE_INSUFFICIENT"):
            evaluate_typed_review(plan=operator_required,
                expected_plan_root=operator_required["review_plan_root"],
                passes=[review_pass(operator_required, receipt["root"])], findings=[],
                evidence_catalog=catalog, evidence_sources=sources,
                expected_evidence_catalog_root=catalog["catalog_root"])

    def test_program_graph_closed_case_resolves_catalog_check_and_root(self):
        subject = root("r042-subject")
        check_id = "tests.test_evidence_closure_r042.Example.test_exact"
        receipt = qualification(subject, [check_id])
        sources = [{"source_kind": "PUBLIC_QUALIFICATION", "record": receipt}]
        catalog = build_review_evidence_catalog(subject_root=subject,
            sources=sources)
        node = {"node_id": "case.r042", "kind": "ACCEPTANCE_CASE", "title": "Exact closure",
                "status": "CLOSED", "acceptance_predicate_id": "predicate.r042",
                "direct_check_id": check_id, "evidence_roots": [receipt["root"]],
                "priority": 1, "risk_reduction": 1, "unblock_value": 1,
                "estimated_cost": 1, "reason_codes": ["EXACT_RECEIPT"]}
        request = {"graph_id": "graph.r042", "specification": {"objective": "Exact closure",
            "outcome_ids": ["outcome.r042"]}, "cm1": {"required_acceptance_case_ids": ["case.r042"],
            "closure_requires_evidence": True, "prerequisite_acyclic": True,
            "unknown_status_fails_closed": True},
            "cm2": {"ranking": ["PRIORITY"], "tie_break": "NODE_ID_ASCENDING"},
            "instance_configuration": {"project_root": root("project"), "subject_root": subject,
                "journal_head_root": root("journal"), "standards_root": root("standards"),
                "owner_role_ids": ["GOVERNOR"], "environment_roots": [root("environment")],
                "budget": {"maximum_active_work": 1, "maximum_estimated_cost": 1},
                "review_evidence_catalog": catalog,
                "review_evidence_sources": sources,
                "expected_review_evidence_catalog_root": catalog["catalog_root"]},
            "predecessor_graph_root": None, "nodes": [node], "edges": []}
        graph = build_program_graph(**request)
        self.assertEqual(graph["instance_configuration"]["review_evidence_catalog"]["catalog_root"],
                         catalog["catalog_root"])
        narrowed = deepcopy(request)
        narrowed["nodes"][0]["evidence_roots"] = [root("wrong")]
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_ROOT_UNRESOLVED"):
            build_program_graph(**narrowed)

    def test_tss_pass_cells_have_invariant_specific_executable_evidence(self):
        suite = run_temporal_demonstration_suite()
        cells = [row for row in suite["matrix_cells"] if row["status"] == "PASS_DEMONSTRATED"]
        self.assertEqual(len(cells), 22)
        self.assertEqual(len({row["evidence"]["check_id"] for row in cells}), 22)
        for row in cells:
            self.assertEqual(row["evidence"]["check_id"],
                f"tss.matrix.{row['realization_id']}.{row['invariant_id']}")
            self.assertTrue(row["evidence"]["observations"])

    def test_cold_boot_skill_selection_refuses_cache_artifacts(self):
        spec = importlib.util.spec_from_file_location(
            "cold_boot_builder", ROOT / "tools" / "build_pippi_cold_boot.py")
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            (base / "SKILL.md").write_text("ok", encoding="utf-8")
            (base / "helper.py").write_text("x=1", encoding="utf-8")
            cache = base / "__pycache__"; cache.mkdir()
            (cache / "helper.pyc").write_bytes(b"ambient")
            (base / "loose.pyo").write_bytes(b"ambient")
            self.assertEqual([path.relative_to(base).as_posix()
                              for path in module.skill_files(base)], ["SKILL.md", "helper.py"])

    def test_sdk_inputs_are_declared_source_or_exact_release_metadata(self):
        spec = importlib.util.spec_from_file_location(
            "release_builder", ROOT / "tools" / "build_release.py")
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        manifest = json.loads((ROOT / "release" / "SOURCE-MANIFEST.json").read_text(encoding="utf-8"))
        declared = {row["path"] for row in manifest["members"]}
        allowed_metadata = {"release/SOURCE-MANIFEST.json", "release/RELEASE-IDENTITY.json"}
        observed = {path.relative_to(ROOT).as_posix() for path in module.sdk_files()}
        self.assertTrue(observed <= declared | allowed_metadata)
        self.assertFalse(any(path.startswith(("campaign/", "evidence/"))
                             or "__pycache__" in path or path.endswith((".pyc", ".pyo"))
                             for path in observed))

    def test_program_closure_ids_are_publicly_discoverable(self):
        program = json.loads((ROOT / "program" / "evidence-closure-r042" / "PROGRAM.json")
                             .read_text(encoding="utf-8"))
        loader = unittest.TestLoader()
        test_ids = sorted(case.id() for case in _flatten(loader.discover(str(ROOT / "tests"))))
        self.assertEqual(program["case_count"], 10)
        self.assertTrue(set(program["direct_closure_check_ids"]).issubset(test_ids))

    def test_operator_runner_binds_subject_receipt_and_case_denominator(self):
        source = (ROOT / "tools" / "run_evidence_closure_r042_tier1.py").read_text(encoding="utf-8")
        for required in ("CONTROL-EXACT-SUBJECT", "CONTROL-QUALIFICATION-BINDING",
                         "CONTROL-ACCEPTANCE-DENOMINATOR", "qualification_root",
                         "subject_root", "builder_authored", "operator_executed"):
            self.assertIn(required, source)

    def test_r041_review_return_is_preserved_as_predecessor_only(self):
        custody = json.loads((ROOT / "program" / "evidence-closure-r042" /
                              "PREDECESSOR-REVIEW-CUSTODY.json").read_text(encoding="utf-8"))
        self.assertFalse(custody["satisfies_r042_acceptance_case"])
        self.assertEqual(custody["role"], "FROZEN_PREDECESSOR_REVIEW_RETURN")
        for row in custody["members"]:
            path = ROOT / row["path"]
            self.assertEqual(path.stat().st_size, row["bytes"])
            self.assertEqual(__import__("hashlib").sha256(path.read_bytes()).hexdigest(), row["sha256"])

    def test_dashboard_requires_catalog_bound_recomputation(self):
        source = (ROOT / "src" / "ucm" / "pippi_dashboard.py").read_text(encoding="utf-8")
        self.assertIn('read("REVIEW-EVIDENCE-CATALOG.json")', source)
        self.assertIn('read("REVIEW-EVIDENCE-SOURCES.json")', source)
        self.assertIn('expected_review_evidence_catalog_root', source)
        self.assertIn('status["review_evidence_catalog_root"]', source)


def _flatten(suite):
    cases = []
    for item in suite:
        cases.extend(_flatten(item) if isinstance(item, unittest.TestSuite) else [item])
    return cases


if __name__ == "__main__":
    unittest.main()
