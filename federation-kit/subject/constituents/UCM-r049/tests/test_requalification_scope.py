from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from uclop.canonical import root
from ucm import invoke
from ucm.pippi_adaptive import mediation_library
from ucm.pippi_constitution import build_constitutional_standards_atlas
from ucm.profiles import profile_allows_surface
from ucm.requalification_scope import (
    build_claim_dependency_map,
    build_evidence_scope_profile,
    evaluate_requalification_impact,
    validate_requalification_impact,
)


ROOT = Path(__file__).resolve().parents[1]


def h(label: str) -> str:
    return root({"label": label})


def components(prefix: str = "before", *, incomplete: bool = False):
    rows = [
        ("external", "EXTERNAL_DEPENDENCIES", []),
        ("protocol", "PROTOCOLS_SCHEMAS", ["external"]),
        ("runtime", "RUNTIME_EFFECTS", ["protocol"]),
        ("adapter", "ADAPTERS", ["protocol", "runtime"]),
        ("tests", "TESTS", ["adapter", "runtime"]),
        ("validator", "VALIDATORS", ["protocol"]),
        ("packaging", "PACKAGING_CI_DOCS", ["runtime"]),
    ]
    return [{
        "component_id": component_id,
        "role": role,
        "state_root": h(f"{prefix}:{component_id}:state"),
        "semantic_root": h(f"stable:{component_id}:semantic"),
        "governance_root": h(f"stable:{component_id}:governance"),
        "environment_root": h(f"stable:{component_id}:environment"),
        "depends_on_component_ids": dependencies,
        "closure_coverage": "INCOMPLETE" if incomplete and component_id == "adapter" else "COMPLETE",
    } for component_id, role, dependencies in rows]


def profile(prefix: str = "before", *, incomplete: bool = False):
    return build_evidence_scope_profile(
        profile_id="MOSAIC.REQUALIFICATION.DEMO",
        profile_version="v0.1",
        subject_root=h(f"{prefix}:subject"),
        jurisdiction_root=h("jurisdiction"),
        policy_root=h("policy"),
        components=components(prefix, incomplete=incomplete),
    )


def claims(scope):
    def claim(claim_id, claim_class, component_ids, operation_class="PURE",
              raw=False, freshness=False):
        return {
            "claim_id": claim_id,
            "lane_id": f"lane:{claim_id}",
            "case_id": f"case:{claim_id}",
            "claim_class": claim_class,
            "component_ids": sorted(set(component_ids + ["validator"])),
            "environment_roots": [h(f"environment:{claim_id}")],
            "validator_component_id": "validator",
            "raw_evidence_roots": [h(f"evidence:{claim_id}")] if raw else [],
            "operation_class": operation_class,
            "raw_evidence_revalidation_allowed": raw,
            "freshness_required": freshness,
            "closure_coverage": "COMPLETE",
        }
    return build_claim_dependency_map(
        profile=scope,
        map_id="MOSAIC.REQUALIFICATION.CLAIMS",
        map_version="v0.1",
        claims=[
            claim("runtime", "RUNTIME_BEHAVIOR", ["runtime"]),
            claim("effect", "EFFECT_SAFETY", ["adapter", "runtime"],
                  operation_class="MUTATION", raw=True, freshness=True),
            claim("test", "TEST_CONFORMANCE", ["tests"]),
            claim("protocol", "PROTOCOL_CONFORMANCE", ["protocol"]),
            claim("package", "PACKAGING_CUSTODY", ["packaging"]),
            claim("validator", "VALIDATOR_CONFORMANCE", ["validator"], raw=True),
        ],
    )


def changed_profile(before, *component_ids):
    after_components = deepcopy(before["components"])
    for row in after_components:
        if row["component_id"] in component_ids:
            row["state_root"] = h(f"after:{row['component_id']}:state")
    return build_evidence_scope_profile(
        profile_id=before["profile_id"],
        profile_version=before["profile_version"],
        subject_root=h("after:subject"),
        jurisdiction_root=before["jurisdiction_root"],
        policy_root=before["policy_root"],
        components=after_components,
    )


def freshness(status: str = "FRESH"):
    return [{"claim_id": "effect", "status": status,
             "evidence_root": h(f"freshness:effect:{status}")
             if status != "UNKNOWN" else None}]


class RequalificationScopeTests(unittest.TestCase):
    def test_packaging_only_change_retains_runtime_and_effect_claims(self):
        before = profile(); mapping = claims(before)
        after = changed_profile(before, "packaging")
        impact = evaluate_requalification_impact(
            before_profile=before, after_profile=after, claim_map=mapping,
            current_freshness=freshness(),
            release_candidate=False, candidate_frozen=False,
            review_saturation_root=None)
        dispositions = {row["claim_id"]: row["disposition"]
                        for row in impact["claim_dispositions"]}
        self.assertEqual(dispositions["package"], "RERUN_PURE_CHECK")
        self.assertEqual(dispositions["runtime"], "RETAIN")
        self.assertEqual(dispositions["effect"], "RETAIN")
        self.assertEqual(impact["status"], "IMPACT_PLAN_READY")
        self.assertFalse(impact["release_qualified"])
        validate_requalification_impact(
            before_profile=before, after_profile=after,
            claim_map=mapping, value=impact)

    def test_validator_change_revalidates_raw_evidence_without_replaying_effect(self):
        before = profile(); mapping = claims(before)
        impact = evaluate_requalification_impact(
            before_profile=before,
            after_profile=changed_profile(before, "validator"),
            claim_map=mapping, current_freshness=freshness(), release_candidate=False,
            candidate_frozen=False, review_saturation_root=None)
        dispositions = {row["claim_id"]: row for row in impact["claim_dispositions"]}
        self.assertEqual(dispositions["validator"]["disposition"],
                         "REVALIDATE_RAW_EVIDENCE")
        self.assertEqual(dispositions["effect"]["disposition"],
                         "REVALIDATE_RAW_EVIDENCE")
        self.assertFalse(dispositions["effect"]["effect_authorized"])
        self.assertEqual(dispositions["runtime"]["disposition"],
                         "RERUN_PURE_CHECK")

    def test_effect_dependency_change_is_held_for_authorized_lane(self):
        before = profile(); mapping = claims(before)
        impact = evaluate_requalification_impact(
            before_profile=before,
            after_profile=changed_profile(before, "adapter"),
            claim_map=mapping, current_freshness=freshness(), release_candidate=False,
            candidate_frozen=False, review_saturation_root=None)
        effect = next(row for row in impact["claim_dispositions"]
                      if row["claim_id"] == "effect")
        self.assertEqual(effect["disposition"],
                         "EFFECTFUL_CASE_HELD_FOR_AUTHORIZED_LANE")
        self.assertFalse(impact["effect_execution_authorized"])

    def test_incomplete_closure_and_unfrozen_release_fail_broadly_closed(self):
        before = profile(incomplete=True); mapping = claims(before)
        impact = evaluate_requalification_impact(
            before_profile=before,
            after_profile=changed_profile(before, "packaging"),
            claim_map=mapping, current_freshness=freshness(), release_candidate=True,
            candidate_frozen=False, review_saturation_root=None)
        self.assertEqual(impact["status"],
                         "HOLD_PRE_CAMPAIGN_SATURATION_OR_FREEZE")
        self.assertIn("DEPENDENCY_CLOSURE_INCOMPLETE",
                      impact["global_reason_codes"])
        self.assertTrue(all(row["disposition"] == "FULL_QUALIFICATION"
                            for row in impact["claim_dispositions"]))
        self.assertTrue(impact["full_denominator_requalification_required_for_release"])

    def test_release_candidate_never_reuses_impact_as_release_qualification(self):
        before = profile(); mapping = claims(before)
        impact = evaluate_requalification_impact(
            before_profile=before,
            after_profile=changed_profile(before, "packaging"),
            claim_map=mapping, current_freshness=freshness(), release_candidate=True,
            candidate_frozen=True, review_saturation_root=h("saturation"))
        self.assertTrue(impact["campaign_ready"])
        self.assertEqual(impact["status"], "IMPACT_PLAN_READY")
        self.assertFalse(impact["release_qualified"])
        self.assertTrue(impact["full_denominator_requalification_required_for_release"])

    def test_stale_or_unknown_effect_evidence_never_retains_or_replays(self):
        before = profile(); mapping = claims(before)
        for status in ("STALE", "UNKNOWN"):
            impact = evaluate_requalification_impact(
                before_profile=before, after_profile=changed_profile(before),
                claim_map=mapping, current_freshness=freshness(status),
                release_candidate=False, candidate_frozen=False,
                review_saturation_root=None)
            effect = next(row for row in impact["claim_dispositions"]
                          if row["claim_id"] == "effect")
            self.assertEqual(effect["disposition"],
                             "EFFECTFUL_CASE_HELD_FOR_AUTHORIZED_LANE")
            self.assertIn("EVIDENCE_FRESHNESS_NOT_FRESH", effect["reason_codes"])
            self.assertFalse(effect["effect_authorized"])

    def test_cli_abi_profiles_and_constitutional_surfaces_are_aligned(self):
        before = profile()
        request = {
            "schema": "mosaic.ucm.request.v0.1",
            "surface": "BUILD_EVIDENCE_SCOPE_PROFILE",
            "payload": {
                "profile_id": before["profile_id"],
                "profile_version": before["profile_version"],
                "subject_root": before["subject_root"],
                "jurisdiction_root": before["jurisdiction_root"],
                "policy_root": before["policy_root"],
                "components": before["components"],
            },
            "request_id": "requalification-scope-abi",
        }
        self.assertEqual(invoke(request)["result"], before)
        for surface in ("BUILD_EVIDENCE_SCOPE_PROFILE",
                        "BUILD_CLAIM_DEPENDENCY_MAP",
                        "EVALUATE_REQUALIFICATION_IMPACT"):
            self.assertEqual(profile_allows_surface("AUTHORING", surface)["status"],
                             "PASS_ALLOWED")
        self.assertEqual(profile_allows_surface(
            "VERIFY_ONLY", "EVALUATE_REQUALIFICATION_IMPACT")["status"],
            "PASS_ALLOWED")
        rules = {row["rule_id"] for row in mediation_library()["rules"]}
        self.assertIn("EVIDENCE_SCOPE_AND_REQUALIFICATION_DISCIPLINE", rules)
        atlas = build_constitutional_standards_atlas()
        standard = next(row for row in atlas["rules"]
                        if row["rule_id"] ==
                        "EVIDENCE_SCOPE_AND_REQUALIFICATION_DISCIPLINE")
        self.assertIn("EVALUATE_REQUALIFICATION_IMPACT",
                      standard["capability_surfaces"])

    def test_cli_help_is_pure_and_lists_all_three_writer_aids(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder)
            before = list(path.iterdir())
            completed = subprocess.run(
                [sys.executable, "-m", "ucm.cli", "qualification-build", "--help"],
                cwd=path, env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
                capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("scope-profile", completed.stdout)
            self.assertIn("claim-map", completed.stdout)
            self.assertIn("impact", completed.stdout)
            self.assertEqual(list(path.iterdir()), before)

    def test_two_consumer_demonstration_is_exact_and_non_authorizing(self):
        check = subprocess.run(
            [sys.executable, "-B",
             str(ROOT / "tools/build_requalification_scope_r038_demo.py"),
             "--check"], cwd=ROOT, capture_output=True, text=True,
            env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        result = json.loads(check.stdout)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["adversarial_cases_executed"], 0)
        demonstration = json.loads((ROOT / "examples/requalification-scope/DEMONSTRATION.json")
                                   .read_text(encoding="utf-8"))
        self.assertEqual(demonstration["consumer_ids"], ["MMC", "UCM"])
        self.assertTrue(all(demonstration["assertions"].values()))
        self.assertFalse(demonstration["effect_execution_authorized"])
        self.assertFalse(demonstration["release_qualified"])


if __name__ == "__main__":
    unittest.main()
