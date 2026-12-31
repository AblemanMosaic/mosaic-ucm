from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

from uclop.canonical import Refusal, root
from ucm.operator_controls import build_operator_case_result, validate_operator_case_result
from ucm.review_evidence import validate_portable_review_semantics
from ucm.review_convergence import (
    build_review_convergence_freeze,
    build_review_packaging_admission,
)

from tests.test_review_convergence import evaluate, fixture


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "campaign/review-convergence-r049"
if str(ROOT / "tools") not in sys.path:
    sys.path.append(str(ROOT / "tools"))
import check_active_generated_contracts
from review_convergence_r049_attacks import ATTACKS, run_attack_denominator


class ReviewConvergenceR049Tests(unittest.TestCase):
    def test_complete_eight_attack_denominator_executes_directly(self):
        subject = root("r049-test-subject")
        journal = root("r049-test-journal")
        result = run_attack_denominator(
            subject_root=subject, mutation_journal_root=journal,
            producer_paths=[ROOT / "tools/review_convergence_r049_attacks.py",
                            ROOT / "src/ucm/review_convergence.py",
                            ROOT / "src/ucm/review_evidence.py"],
            producer_root=ROOT)
        self.assertEqual([row["attack_id"] for row in result["attack_observations"]],
                         list(ATTACKS))
        self.assertTrue(all(row["status"] == "PASS"
                            for row in result["attack_observations"]))
        self.assertEqual(len(result["case_results"]), 8)

    def test_successor_packaging_admission_resolves_exact_freeze(self):
        evaluation = evaluate(fixture())
        freeze = build_review_convergence_freeze(
            evaluation=evaluation,
            expected_evaluation_root=evaluation["evaluation_root"])
        admission = build_review_packaging_admission(
            freeze=freeze, expected_freeze_root=freeze["freeze_root"],
            package_purpose="INDEPENDENT_REVIEW")
        self.assertEqual(admission["frozen_candidate_root"],
                         evaluation["current_candidate_root"])
        with self.assertRaisesRegex(Refusal, "REVIEW_CONVERGENCE_FREEZE_INVALID"):
            build_review_packaging_admission(
                freeze=freeze, expected_freeze_root=root("foreign-freeze"),
                package_purpose="INDEPENDENT_REVIEW")

    def test_operator_case_records_exact_expected_and_observed_codes(self):
        case = build_operator_case_result(
            case_id="attack.example", status="PASS",
            expected_code="EXPECTED_REFUSAL", observed_code="EXPECTED_REFUSAL",
            evidence_root=root("evidence"))
        self.assertEqual(validate_operator_case_result(case)["observed_code"],
            "EXPECTED_REFUSAL")

    def test_candidate_manifest_carries_complete_r049_producer_closure(self):
        manifest = json.loads((CAMPAIGN / "CANDIDATE-MANIFEST.json").read_text(
            encoding="utf-8"))
        disposition = json.loads((CAMPAIGN / "PREDECESSOR-DISPOSITION.json").read_text(
            encoding="utf-8"))
        names = {row["path"] for row in manifest["members"]}
        required = {
            "tools/build_review_convergence_r049_campaign.py",
            "tools/build_review_convergence_r049_review_kit.py",
            "tools/review_convergence_r049_attacks.py",
            "tools/run_review_convergence_typed_review.py",
            "tests/test_review_convergence.py",
            "tests/test_review_convergence_r049.py",
            "src/ucm/review_evidence.py",
            "src/ucm/review_convergence.py",
        }
        self.assertEqual(required - names, set())
        generated = check_active_generated_contracts.expected_records()
        for path, expected in generated.items():
            relative = path.relative_to(ROOT).as_posix()
            self.assertIn(relative, names)
            self.assertEqual(path.read_bytes(), expected, relative)
        self.assertEqual(len(disposition["predecessor_program_graph_root"]), 64)
        self.assertEqual(len(disposition["predecessor_review_plan_root"]), 64)

    def test_semantic_campaign_records_exclude_user_profile_paths(self):
        for path in sorted(CAMPAIGN.glob("*.json")):
            if "DIAGNOSTICS" in path.name:
                continue
            value = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(validate_portable_review_semantics(value), value,
                             path.name)
        for private_path in (
            "C:\\Users\\private\\tool.exe",
            "C:/Users/private/tool.exe",
            "/home/private/tool",
            "/Users/private/tool",
        ):
            with self.assertRaisesRegex(
                    Refusal, "REVIEW_EVIDENCE_HOST_PRIVATE_PATH"):
                validate_portable_review_semantics({"value": private_path})

    def test_predecessor_operator_pass_is_preserved_with_exact_provenance(self):
        provenance = json.loads((
            CAMPAIGN / "PREDECESSOR-OPERATOR-EVIDENCE.json"
        ).read_text(encoding="utf-8"))
        self.assertEqual(provenance["engineering_revision"], "r048")
        self.assertEqual(provenance["status"], "PASS")
        self.assertTrue(provenance["builder_authored"])
        self.assertTrue(provenance["operator_executed"])
        self.assertEqual(provenance["disposition"],
                         "ACCEPTED_AS_PREDECESSOR_OPERATOR_EVIDENCE")


if __name__ == "__main__":
    unittest.main()

