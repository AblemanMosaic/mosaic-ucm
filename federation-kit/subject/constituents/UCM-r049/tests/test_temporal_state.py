from __future__ import annotations

from copy import deepcopy
import unittest

from ucm import capability_registry
from ucm.capabilities import invoke
from ucm.pippi_adaptive import mediation_library
from ucm.pippi_constitution import build_constitutional_standards_atlas
from ucm.profiles import profile_registry
from ucm.temporal_state import (
    build_causal_cut,
    build_temporal_history,
    build_temporal_projection,
    compile_temporal_state_ir,
    evaluate_conditional_transition,
    run_temporal_demonstration,
    run_temporal_demonstration_suite,
    reconstruct_from_base,
    temporal_state_contract,
    validate_temporal_history,
    validate_temporal_state_contract,
)


class TemporalStateTests(unittest.TestCase):
    def test_contract_separates_cm1_cm2_owners_and_lowering(self):
        contract = temporal_state_contract()
        self.assertEqual(validate_temporal_state_contract(contract), contract)
        self.assertEqual(len(contract["primitives"]), 10)
        self.assertEqual(len(contract["invariants"]), 15)
        self.assertEqual(len(contract["realizations"]), 3)
        self.assertEqual({row["owner"] for row in contract["owners"]}, {
            "AMCAS", "PIPPI", "INTEGRATION_JOURNAL", "DEPENDENCY_EVIDENCE_GRAPH",
            "CCP", "OPERATIONAL_GATEWAY", "TRANSTEMPORAL_CUSTODY"})
        ir = compile_temporal_state_ir(contract)
        self.assertEqual(ir["obligation_count"], 15)
        self.assertTrue(any(row["lowering_mode"] == "EXTERNAL_EVIDENCE_BOUNDARY"
                            for row in ir["obligations"]))
        changed = deepcopy(contract)
        changed["invariants"] = changed["invariants"][:-1]
        from uclop.canonical import root
        changed["contract_root"] = root({key: value for key, value in changed.items()
                                          if key != "contract_root"})
        with self.assertRaisesRegex(ValueError, "TSS_CONTRACT_INVALID"):
            compile_temporal_state_ir(changed)

    def test_three_realizations_pass_fixed_matrix(self):
        suite = run_temporal_demonstration_suite()
        self.assertEqual(suite["status"], "PASS_EXPLICIT_MATRIX_WITH_DECLARED_BOUNDARIES")
        self.assertEqual(suite["demonstration_count"], 3)
        self.assertEqual(suite["matrix_cell_count"], 45)
        self.assertEqual(sum(suite["matrix_status_counts"].values()), 45)
        self.assertGreater(suite["matrix_status_counts"]["EXTERNAL_EVIDENCE_REQUIRED"], 0)
        self.assertGreater(suite["matrix_status_counts"]["NOT_APPLICABLE"], 0)
        self.assertEqual(len({(row["invariant_id"], row["realization_id"])
                              for row in suite["matrix_cells"]}), 45)
        self.assertTrue(all(len(row["cell_root"]) == 64 for row in suite["matrix_cells"]))
        passes = [row for row in suite["matrix_cells"] if row["status"] == "PASS_DEMONSTRATED"]
        self.assertEqual(len({row["evidence"]["check_id"] for row in passes}), len(passes))
        self.assertTrue(all(row["evidence"]["check_id"].endswith(row["invariant_id"])
                            and row["evidence"]["observations"] for row in passes))
        self.assertTrue(all(all(demo["acceptance"].values())
                            for demo in suite["demonstrations"]))

    def test_withdrawal_race_keeps_late_result_but_does_not_admit_it(self):
        demo = run_temporal_demonstration("PIPPI_COURTHOUSE_WITHDRAWAL_RACE")
        self.assertEqual(demo["projection"]["state"]["request_state"], "WITHDRAWN")
        self.assertEqual(demo["projection"]["state"]["returned_results"], 1)
        self.assertEqual(demo["projection"]["state"]["admitted_results"], 0)
        self.assertEqual([cut["status"] for cut in demo["causal_cuts"]],
                         ["INCOMPLETE_IN_FLIGHT_CAUSALITY", "COMPLETE"])

    def test_transactional_conditional_write_and_delivery_record_recovery(self):
        demo = run_temporal_demonstration(
            "TRANSACTIONAL_CONDITIONAL_WRITE_AND_DELIVERY_RECOVERY")
        admitted, stale, range_conflict, recovery = demo["decisions"]
        self.assertEqual(admitted["status"], "ADMIT")
        self.assertEqual(stale["status"], "REFUSE_CONFLICT")
        self.assertEqual(stale["reason_codes"], ["HEAD", "HISTORY_HEAD_CHANGED"])
        self.assertEqual(range_conflict["status"], "REFUSE_CONFLICT")
        self.assertEqual(range_conflict["reason_codes"], ["WRITE_WINDOW_EMPTY"])
        self.assertEqual(recovery["status"], "ADMIT")
        self.assertEqual(demo["projection"]["state"]["counter"], 3)
        self.assertEqual(demo["projection"]["state"]["delivery_state"]["op-a"],
                         "ACKNOWLEDGED")

    def test_archive_base_suffix_correction_and_horizon(self):
        demo = run_temporal_demonstration(
            "ARCHIVE_BASE_SUFFIX_RETENTION_RECONSTRUCTION")
        self.assertEqual(demo["reconstruction"]["state"]["text"], "alpha beta gamma")
        self.assertEqual(demo["horizon_refusal"],
                         "TSS_RECONSTRUCTION_BEFORE_HORIZON_REFUSED")

    def test_resealed_base_snapshot_is_not_alternate_authority(self):
        demo = run_temporal_demonstration(
            "ARCHIVE_BASE_SUFFIX_RETENTION_RECONSTRUCTION")
        forged = deepcopy(demo["base_projection"])
        forged["state"]["text"] = "resealed alternate state"
        from uclop.canonical import root
        forged["projection_root"] = root({key: value for key, value in forged.items()
                                           if key != "projection_root"})
        with self.assertRaisesRegex(ValueError, "TSS_BASE_PROJECTION_MISMATCH"):
            reconstruct_from_base(history=demo["history"], base_projection=forged,
                                  target_position=3, claim_level="LOGICAL_STATE")

    def test_history_tamper_and_missing_reader_refuse(self):
        demo = run_temporal_demonstration("PIPPI_COURTHOUSE_WITHDRAWAL_RACE")
        history = demo["histories"][0]
        altered = deepcopy(history)
        altered["events"][0]["payload"]["work_order_root"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "TSS_HISTORY_INVALID"):
            validate_temporal_history(altered)
        with self.assertRaisesRegex(ValueError, "TSS_HISTORICAL_READER_MISSING"):
            build_temporal_projection(history=history,
                reducer_id="PIPPI_COURTHOUSE_WITHDRAWAL_V1", at_position=3,
                replay_mode="STRICT_ORIGINAL", reader_versions=["REQUEST_SUBMITTED:v1"],
                claim_level="LOGICAL_STATE")
        with self.assertRaisesRegex(ValueError, "TSS_CURRENT_USE_REQUIRES_CCP"):
            widened = build_temporal_history(history_id="CURRENT-USE-TEST", stream_epoch="r040",
                genesis_root="a" * 64, events=[], retention_horizons={"CURRENT_USE": 0})
            build_temporal_projection(history=widened, reducer_id="TRANSACTIONAL_COUNTER_V1",
                at_position=0, replay_mode="STRICT_ORIGINAL", reader_versions=["COUNTER_INCREMENTED:v1"],
                claim_level="CURRENT_USE")
        with self.assertRaisesRegex(ValueError, "TSS_REPLAY_IMPLEMENTATION_UNAVAILABLE"):
            build_temporal_projection(history=history,
                reducer_id="PIPPI_COURTHOUSE_WITHDRAWAL_V1", at_position=3,
                replay_mode="MIXED_VERSION",
                reader_versions=["REQUEST_SUBMITTED:v1", "REQUEST_WITHDRAWN:v1", "RESULT_RETURNED:v1"],
                claim_level="LOGICAL_STATE")

    def test_absence_predicate_detects_phantom(self):
        demo = run_temporal_demonstration(
            "TRANSACTIONAL_CONDITIONAL_WRITE_AND_DELIVERY_RECOVERY")
        history = demo["history"]
        decision = evaluate_conditional_transition(history=history,
            expected_history_head_root=history["head_root"], read_predicates=[{
                "predicate_id": "ACK_NOT_PRESENT", "kind": "EVENT_TYPE_ABSENT",
                "expected": "DELIVERY_ACKNOWLEDGED"}], proposed_events=[{
                "event_id": "never", "statement_kind": "FACT", "event_type": "COUNTER_INCREMENTED",
                "schema_version": 1, "occurred_at": 30, "recorded_at": 30,
                "valid_from": 30, "valid_to": None, "governance_time": 30,
                "effect_time": None, "causation_refs": [], "correlation_id": "test",
                "payload": {"operation_id": "never", "amount": 1}, "authority_root": None}])
        self.assertEqual(decision["status"], "REFUSE_CONFLICT")
        self.assertEqual(decision["reason_codes"], ["ACK_NOT_PRESENT"])

    def test_causal_cut_rejects_denominator_shrink(self):
        demo = run_temporal_demonstration("PIPPI_COURTHOUSE_WITHDRAWAL_RACE")
        expected = [{"history_id": row["history_id"], "stream_epoch": row["stream_epoch"],
                     "history_root": row["history_root"]}
                    for row in sorted(demo["histories"], key=lambda value: value["history_id"])]
        with self.assertRaisesRegex(ValueError, "TSS_CAUSAL_CUT_DENOMINATOR_INVALID"):
            build_causal_cut(histories=demo["histories"], positions={"PIPPI-WORK-ORDER": 2},
                             expected_histories=expected)
        with self.assertRaisesRegex(ValueError, "TSS_CAUSAL_CUT_DENOMINATOR_INVALID"):
            build_causal_cut(histories=demo["histories"][:1],
                             positions={"PIPPI-WORK-ORDER": 2},
                             expected_histories=expected)

    def test_causal_cut_surfaces_unresolved_dependency_and_stream_scopes_ids(self):
        history = build_temporal_history(history_id="A", stream_epoch="r040",
            genesis_root="b" * 64, retention_horizons={"LOGICAL_STATE": 0}, events=[{
                "event_id": "same", "statement_kind": "FACT", "event_type": "DOCUMENT_SET",
                "schema_version": 1, "occurred_at": 1, "recorded_at": 1,
                "valid_from": 1, "valid_to": None, "governance_time": 1,
                "effect_time": None, "causation_refs": ["B:missing"],
                "correlation_id": "test", "payload": {"text": "x"}, "authority_root": None}])
        expected = [{"history_id": "A", "stream_epoch": "r040",
                     "history_root": history["history_root"]}]
        cut = build_causal_cut(histories=[history], positions={"A": 1},
                               expected_histories=expected)
        self.assertEqual(cut["included_event_refs"], ["A:same"])
        self.assertEqual(cut["unresolved_causal_refs"], ["B:missing"])
        self.assertEqual(cut["status"], "INCOMPLETE_UNRESOLVED_CAUSALITY")

    def test_public_abi_profile_atlas_and_pippi_context_converge(self):
        surfaces = {row["name"] for row in capability_registry()["surfaces"]}
        self.assertTrue({"DISCOVER_TEMPORAL_STATE_CONTRACT",
                         "RUN_TEMPORAL_STATE_DEMONSTRATION_SUITE"} <= surfaces)
        authoring = next(row for row in profile_registry()["profiles"]
                         if row["profile_id"] == "AUTHORING")
        request = {"schema": "mosaic.ucm.request.v0.2", "request_id": "tss-test",
                   "surface": "RUN_TEMPORAL_STATE_DEMONSTRATION_SUITE", "payload": {},
                   "profile_selection": {"schema": "mosaic.ucm.product-profile-selection.v0.1",
                       "profile_id": "AUTHORING",
                       "capability_registry_root": capability_registry()["root"]}}
        self.assertEqual(invoke(request)["result"]["matrix_cell_count"], 45)
        self.assertIn("RUN_TEMPORAL_STATE_DEMONSTRATION_SUITE",
                      authoring["surface_names"])
        atlas = build_constitutional_standards_atlas()
        self.assertEqual(len([row for row in atlas["rules"]
                              if row["rule_id"] == "TEMPORAL_STATE_DISCIPLINE"]), 1)
        self.assertIn("TEMPORAL_STATE_CHANGE", mediation_library()["scenario_triggers"])


if __name__ == "__main__":
    unittest.main()
