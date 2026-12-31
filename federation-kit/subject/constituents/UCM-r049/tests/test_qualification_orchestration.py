from __future__ import annotations

from copy import deepcopy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uclop.canonical import Refusal, root
from uclop.custody import OpaqueEd25519KeyStore
from ucm.capabilities import invoke
from ucm.qualification_orchestration import (
    LEASE_ACQUISITION_DOMAIN, LEASE_TERMINAL_DOMAIN,
    VALIDATOR_VERDICT_DOMAIN, build_qualification_case_result,
    build_qualification_result_seal, build_qualification_run_contract,
    build_qualification_run_lease, evaluate_qualification_run,
    prepare_qualification_campaign_advance, validate_qualification_case_result,
)
from ucm.system import capability_registry


def h(value: int) -> str:
    return format(value, "x") * 64


def envelope(schema: str, signed: dict, signed_field: str, root_field: str) -> dict:
    body = {"schema": schema, signed_field: signed}
    return {**body, root_field: root(body)}


class QualificationOrchestrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.keys = OpaqueEd25519KeyStore()
        self.validator_handle = self.keys.install_fixture_seed("WITNESS", b"v" * 32)
        self.lease_handle = self.keys.install_fixture_seed("NODE", b"l" * 32)
        validator_identity = self.keys.identity(self.validator_handle)
        lease_identity = self.keys.identity(self.lease_handle)
        self.fixture_root = h(8)
        self.contract_request = {
            "lane_id": "MOSAIC.QUALIFICATION.TEST", "lane_version": "v0.1",
            "lane_root": h(1), "run_id": "run:test:001",
            "acceptance_case_id": "AC-QUALIFICATION-1", "acceptance_case_root": h(2),
            "direct_closure_check_id": "test_qualification_complete",
            "checkpoint_root": h(3), "plan_root": h(4),
            "fixture_root": self.fixture_root, "runner_root": h(5),
            "pippi_turn_opening_root": h(6),
            "authority_ceiling": {
                "schema": "mosaic.ucm.qualification-authority-ceiling.v0.1",
                "standing": "INFORMATION_ONLY", "authority_effect": "NONE",
                "real_a5": False, "g0": "CLOSED", "execution_authorized": False,
                "campaign_advance_authorized": False,
            },
            "lease_authority": {
                "authority_id": "TEST.LEASE.AUTHORITY", "authority_root": h(7),
                "key_root": lease_identity["key_root"],
                "public_key_hex": lease_identity["public_key_hex"],
                "policy_root": h(9),
            },
            "validators": {
                "TEST.VALIDATOR": {
                    "validator_root": h(10), "validator_policy_root": h(11),
                    "verdict_schema": "mosaic.ucm.qualification-validator-verdict.v0.1",
                    "validator_key_root": validator_identity["key_root"],
                    "validator_public_key_hex": validator_identity["public_key_hex"],
                }
            },
            "resource_keys": ["AUDIO.DEVICE", "FIXTURE.WORKSPACE"],
            "cases": [
                {"case_id": "CASE.PREFLIGHT", "sequence": 1, "phase": "PREFLIGHT",
                 "operation_class": "PURE", "retry_class": "PURE_RECOMPUTE",
                 "subject_root": h(12), "validator_id": "TEST.VALIDATOR",
                 "measurement_ids": ["CHECKSUM"],
                 "coverage_dimensions": {"PLATFORM": "WINDOWS"},
                 "depends_on_case_ids": [], "restoration_required": False,
                 "effect_operation_budget": 0, "dispatch_budget": 0},
                {"case_id": "CASE.MUTATION", "sequence": 2, "phase": "EFFECT",
                 "operation_class": "MUTATION", "retry_class": "MUTATION_RECONCILE_ONLY",
                 "subject_root": h(13), "validator_id": "TEST.VALIDATOR",
                 "measurement_ids": ["OUTPUT"],
                 "coverage_dimensions": {"PLATFORM": "WINDOWS"},
                 "depends_on_case_ids": ["CASE.PREFLIGHT"], "restoration_required": True,
                 "effect_operation_budget": 2, "dispatch_budget": 1},
            ],
        }
        self.contract = build_qualification_run_contract(**self.contract_request)

    def signed_acquisition(self) -> dict:
        body = {
            "schema": "mosaic.ucm.qualification-lease-acquisition-body.v0.1",
            "run_contract_root": self.contract["run_contract_root"],
            "run_id": self.contract["run_id"], "lease_id": "lease:test:001",
            "holder_identity_root": h(14), "fixture_lock_root": h(15),
            "resource_lock_roots": {"AUDIO.DEVICE": h(1), "FIXTURE.WORKSPACE": h(2)},
            "lease_policy_root": h(9), "acquired_at_ns": 100,
            "not_after_ns": 1000, "status": "ACQUIRED",
            "standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED",
        }
        signed = self.keys.sign(self.lease_handle, LEASE_ACQUISITION_DOMAIN, body)
        return envelope("mosaic.ucm.qualification-lease-acquisition.v0.1",
                        signed, "signed_receipt", "receipt_root")

    def signed_verdict(self, case_id: str, outcome: str = "PASS") -> dict:
        mutation = case_id == "CASE.MUTATION"
        body = {
            "schema": "mosaic.ucm.qualification-validator-verdict-body.v0.1",
            "run_contract_root": self.contract["run_contract_root"],
            "run_id": self.contract["run_id"], "case_id": case_id,
            "validator_id": "TEST.VALIDATOR", "validator_root": h(10),
            "validator_policy_root": h(11), "invocation_root": h(4),
            "observed_fixture_root": self.fixture_root,
            "measurement_roots": {"OUTPUT" if mutation else "CHECKSUM": h(5)},
            "raw_custody_roots": [h(6)],
            "operation_instance_roots": [h(7)] if mutation else [],
            "outcome": outcome,
            "restoration_outcome": "PASS" if mutation else "NOT_APPLICABLE",
            "acceptance_granted": False, "campaign_advance_authorized": False,
            "standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED",
        }
        signed = self.keys.sign(self.validator_handle, VALIDATOR_VERDICT_DOMAIN, body)
        return envelope("mosaic.ucm.qualification-validator-verdict.v0.1",
                        signed, "signed_verdict", "verdict_root")

    def results(self) -> list[dict]:
        return [build_qualification_case_result(
                    contract=self.contract, validator_verdict=self.signed_verdict(case_id))
                for case_id in self.contract["case_ids"]]

    def signed_terminal(self, lease: dict, seal: dict) -> dict:
        body = {
            "schema": "mosaic.ucm.qualification-lease-terminal-body.v0.1",
            "run_contract_root": self.contract["run_contract_root"],
            "run_id": self.contract["run_id"], "run_lease_root": lease["run_lease_root"],
            "result_seal_root": seal["result_seal_root"], "lease_id": lease["lease_id"],
            "holder_identity_root": lease["holder_identity_root"],
            "final_fixture_root": self.fixture_root, "restoration_status": "PASS",
            "resource_release_receipt_roots": {
                "AUDIO.DEVICE": h(8), "FIXTURE.WORKSPACE": h(9)},
            "released_at_ns": 200, "status": "RELEASED",
            "standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED",
        }
        signed = self.keys.sign(self.lease_handle, LEASE_TERMINAL_DOMAIN, body)
        return envelope("mosaic.ucm.qualification-lease-terminal.v0.1",
                        signed, "signed_receipt", "receipt_root")

    def test_full_lifecycle_is_exact_non_authorizing_and_restored(self) -> None:
        lease = build_qualification_run_lease(
            contract=self.contract, acquisition_receipt=self.signed_acquisition())
        results = self.results()
        evaluation = evaluate_qualification_run(contract=self.contract, results=results)
        self.assertEqual(evaluation["status"], "PASS_LOCAL_SINGLE_HOST")
        seal = build_qualification_result_seal(
            contract=self.contract, results=results, evaluation=evaluation, lease=lease,
            source_manifest_root=h(1), environment_root=h(2), custody_index_root=h(3),
            seal_observed_at_ns=150, time_evidence_root=h(4))
        proposal = prepare_qualification_campaign_advance(
            contract=self.contract, results=results, evaluation=evaluation, lease=lease,
            seal=seal, lease_terminal_receipt=self.signed_terminal(lease, seal),
            predecessor_checkpoint_root=h(5), predecessor_ledger_root=h(6),
            pippi_terminal_root=h(7), proposed_checkpoint_path="program/checkpoint.json",
            proposed_ledger_path="program/ledger.json")
        self.assertEqual(proposal["status"], "PREPARED_NOT_AUTHORIZED")
        self.assertFalse(proposal["commit_authorized"])
        self.assertEqual(proposal["authority_effect"], "NONE")

    def test_resealed_caller_outcome_cannot_replace_signed_verdict(self) -> None:
        result = self.results()[0]
        tampered = deepcopy(result)
        tampered["outcome"] = "FAIL"
        body = {key: value for key, value in tampered.items() if key != "case_result_root"}
        tampered["case_result_root"] = root(body)
        with self.assertRaises(Refusal):
            validate_qualification_case_result(self.contract, tampered)
        verdict = self.signed_verdict("CASE.PREFLIGHT")
        verdict["signed_verdict"]["body"]["outcome"] = "FAIL"
        verdict_body = {key: value for key, value in verdict.items() if key != "verdict_root"}
        verdict["verdict_root"] = root(verdict_body)
        with self.assertRaises(Refusal):
            build_qualification_case_result(contract=self.contract,
                                            validator_verdict=verdict)

    def test_unknown_mutation_requires_reconciliation_without_redispatch(self) -> None:
        first = build_qualification_case_result(
            contract=self.contract,
            validator_verdict=self.signed_verdict("CASE.PREFLIGHT"))
        unknown = build_qualification_case_result(
            contract=self.contract,
            validator_verdict=self.signed_verdict("CASE.MUTATION", "UNKNOWN"))
        evaluation = evaluate_qualification_run(contract=self.contract,
                                                results=[first, unknown])
        self.assertEqual(evaluation["status"],
                         "HOLD_UNKNOWN_MUTATION_RECONCILIATION_REQUIRED")
        self.assertEqual(evaluation["resume_action"], "RECONCILE_WITHOUT_REDISPATCH")
        self.assertFalse(evaluation["effect_redispatch_allowed"])

    def test_lease_receipts_are_signed_and_policy_bound(self) -> None:
        acquisition = self.signed_acquisition()
        acquisition["signed_receipt"]["body"]["lease_policy_root"] = h(4)
        body = {key: value for key, value in acquisition.items() if key != "receipt_root"}
        acquisition["receipt_root"] = root(body)
        with self.assertRaises(Refusal):
            build_qualification_run_lease(contract=self.contract,
                                          acquisition_receipt=acquisition)

    def test_dependency_graph_exposes_only_ready_cases(self) -> None:
        initial = evaluate_qualification_run(contract=self.contract, results=[])
        self.assertEqual(initial["status"], "HOLD_COVERAGE_INCOMPLETE")
        self.assertEqual(initial["next_ready_case_ids"], ["CASE.PREFLIGHT"])
        first = build_qualification_case_result(
            contract=self.contract,
            validator_verdict=self.signed_verdict("CASE.PREFLIGHT"))
        second = evaluate_qualification_run(contract=self.contract, results=[first])
        self.assertEqual(second["next_ready_case_ids"], ["CASE.MUTATION"])

    def test_campaign_advance_requires_signed_release_and_restoration(self) -> None:
        lease = build_qualification_run_lease(
            contract=self.contract, acquisition_receipt=self.signed_acquisition())
        results = self.results()
        evaluation = evaluate_qualification_run(contract=self.contract, results=results)
        seal = build_qualification_result_seal(
            contract=self.contract, results=results, evaluation=evaluation, lease=lease,
            source_manifest_root=h(1), environment_root=h(2), custody_index_root=h(3),
            seal_observed_at_ns=150, time_evidence_root=h(4))
        terminal = self.signed_terminal(lease, seal)
        terminal["signed_receipt"]["body"]["restoration_status"] = "UNKNOWN"
        signed = self.keys.sign(
            self.lease_handle, LEASE_TERMINAL_DOMAIN,
            terminal["signed_receipt"]["body"])
        terminal = envelope("mosaic.ucm.qualification-lease-terminal.v0.1",
                            signed, "signed_receipt", "receipt_root")
        with self.assertRaisesRegex(Refusal, "QUALIFICATION_LEASE_NOT_CLOSED"):
            prepare_qualification_campaign_advance(
                contract=self.contract, results=results, evaluation=evaluation, lease=lease,
                seal=seal, lease_terminal_receipt=terminal,
                predecessor_checkpoint_root=h(5), predecessor_ledger_root=h(6),
                pippi_terminal_root=h(7), proposed_checkpoint_path="program/checkpoint.json",
                proposed_ledger_path="program/ledger.json")

    def test_second_consumer_and_public_abi_use_the_neutral_surface(self) -> None:
        alternate = deepcopy(self.contract_request)
        alternate["lane_id"] = "MOSAIC.MEDIA.CENTER.QUALIFICATION"
        alternate["run_id"] = "run:mmc:001"
        alternate["acceptance_case_id"] = "AC-MMC-QUALIFICATION"
        result = invoke({"schema": "mosaic.ucm.request.v0.1",
                         "surface": "BUILD_QUALIFICATION_RUN_CONTRACT",
                         "payload": alternate, "request_id": "test-neutral-lane"})
        self.assertEqual(result["result"]["lane_id"],
                         "MOSAIC.MEDIA.CENTER.QUALIFICATION")
        registry = {row["name"]: row for row in capability_registry()["surfaces"]}
        self.assertEqual(registry["BUILD_QUALIFICATION_RUN_CONTRACT"]["system"],
                         "QUALIFICATION_ORCHESTRATION")
        self.assertEqual(registry["PREPARE_QUALIFICATION_CAMPAIGN_ADVANCE"]
                         ["effect_scope"], "PURE_COMPUTATION")

    def test_neutral_core_contains_no_mara_or_reaeq_binding(self) -> None:
        source = (ROOT / "src/ucm/qualification_orchestration.py").read_text(
            encoding="utf-8").upper()
        self.assertNotIn("MARA", source)
        self.assertNotIn("REAEQ", source)

    def test_documentation_and_skill_expose_lane_discipline(self) -> None:
        guide = (ROOT / "docs/QUALIFICATION-ORCHESTRATION.md").read_text(encoding="utf-8")
        skill = (ROOT / "skill/ucm-pippi-mediated-agent/SKILL.md").read_text(
            encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("UNKNOWN mutation", guide)
        self.assertIn("QUALIFICATION_LANE_DISCIPLINE", skill)
        self.assertIn("qualification orchestration", readme.lower())


if __name__ == "__main__":
    unittest.main()
