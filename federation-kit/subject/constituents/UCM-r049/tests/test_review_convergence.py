from __future__ import annotations

from copy import deepcopy
import unittest

from uclop.canonical import Refusal, root
from ucm.practice_registry import build_practice_registry
from ucm.review_anchors import build_review_closure_anchors, validate_review_closure_anchors
from ucm.review_convergence import (
    build_review_attack_observation,
    build_review_convergence_freeze,
    build_review_convergence_mutation,
    build_review_convergence_mutation_journal,
    build_review_convergence_pass,
    build_review_convergence_policy,
    build_review_packaging_admission,
    evaluate_review_convergence,
    review_convergence_contract,
)
from ucm.review_evidence import (
    build_review_evidence_catalog,
    build_review_evidence_support,
    build_review_tool_check,
)


def r(label: str) -> str:
    return root(label)


FAMILIES = ["PROXY_VERIFICATION", "SELF_ATTESTATION"]
CASES = ["case.attack", "case.closure"]
LANES = ["FAIL_CLOSED_HARDENING", "SEMANTIC_CORRECTNESS"]
ATTACKS = ["attack.producer-swap", "attack.synthetic-result"]


def policy():
    return build_review_convergence_policy(
        policy_id="test.convergence", baseline_subject_root=r("baseline"),
        review_program_root=r("review-program"), program_graph_root=r("program-graph"),
        required_finding_family_ids=FAMILIES,
        required_acceptance_case_ids=CASES, required_lane_ids=LANES,
        required_attack_obligation_ids=ATTACKS,
        quiet_pass_window=2, maximum_repair_rounds=4)


def journal(candidate: str):
    mutation = build_review_convergence_mutation(
        mutation_id="mutation.1", sequence=1,
        predecessor_candidate_root=r("baseline"), resulting_candidate_root=candidate,
        predecessor_mutation_root=None, work_unit_root=r("work-unit"),
        change_root=r("change"), evidence_root=r("change-evidence"))
    return build_review_convergence_mutation_journal(
        baseline_candidate_root=r("baseline"), mutations=[mutation])


def tool(check_id: str, subject: str, ordinal: int = 0,
         predecessor: str | None = None):
    producer = build_review_evidence_support(
        support_kind="PRODUCER_ARTIFACT", support_id="producer." + check_id,
        subject_root=subject,
        payload={"members": [{"path": "checks/" + check_id,
                               "bytes": len(check_id), "sha256": r(check_id)}],
                 "member_count": 1})
    environment = build_review_evidence_support(
        support_kind="ENVIRONMENT", support_id="environment.test",
        subject_root=subject,
        payload={"runtime": "python-test", "platform": "portable"})
    command_id = "command." + check_id
    command = build_review_evidence_support(
        support_kind="COMMAND", support_id=command_id,
        subject_root=subject,
        payload={"command_id": command_id, "argv": ["python", "-m", check_id],
                 "working_directory_policy": "SUBJECT_ROOT",
                 "producer_artifact_root": producer["support_root"]})
    output = build_review_evidence_support(
        support_kind="SEMANTIC_OUTPUT", support_id="output." + check_id,
        subject_root=subject,
        payload={"check_id": check_id, "exit_code": 0, "status": "PASS"})
    record = build_review_tool_check(
        check_id=check_id, subject_root=subject,
        producer_artifact_root=producer["support_root"],
        command_id=command_id, input_roots=[subject],
        environment_roots=[environment["support_root"]], execution_ordinal=ordinal,
        predecessor_execution_root=predecessor, exit_code=0,
        semantic_output_root=output["support_root"])
    return {"source_kind": "TOOL_CHECK", "record": record,
            "support_records": sorted([producer, environment, command, output],
                                      key=lambda row: row["support_root"])}


def fixture(*, include_passes=True, include_attacks=True):
    candidate = r("candidate")
    mutation_journal = journal(candidate)
    records = []
    family_checks = {family: "closure.family." + family.lower() for family in FAMILIES}
    case_checks = {case: "closure." + case for case in CASES}
    for check_id in [*family_checks.values(), *case_checks.values()]:
        records.append(tool(check_id, candidate))
    attack_checks = {attack: "court." + attack for attack in ATTACKS}
    if include_attacks:
        for check_id in attack_checks.values():
            records.append(tool(check_id, candidate))
    pass_rows = []
    previous_pass = None
    if include_passes:
        previous_execution = {}
        for sequence in (1, 2):
            lane_checks = {}
            pass_family_checks = {}
            for lane in LANES:
                check_id = f"pass.{sequence}.lane.{lane.lower()}"
                source = tool(check_id, candidate, sequence, previous_execution.get(lane))
                records.append(source); lane_checks[lane] = source["record"]
                previous_execution[lane] = source["record"]["record_root"]
            for family in FAMILIES:
                check_id = f"pass.{sequence}.family.{family.lower()}"
                source = tool(check_id, candidate, sequence)
                records.append(source); pass_family_checks[family] = source["record"]
            pass_row = build_review_convergence_pass(
                pass_id=f"pass.{sequence}", pass_sequence=sequence,
                predecessor_pass_root=previous_pass, candidate_root=candidate,
                mutation_journal_root=mutation_journal["mutation_journal_root"],
                lane_observations=[{"lane_id": lane,
                    "check_id": lane_checks[lane]["check_id"],
                    "evidence_roots": [lane_checks[lane]["record_root"]]} for lane in LANES],
                family_observations=[{"family_id": family,
                    "disposition": "UNCHANGED_CLOSED",
                    "check_id": pass_family_checks[family]["check_id"],
                    "evidence_roots": [pass_family_checks[family]["record_root"]]}
                    for family in FAMILIES])
            pass_rows.append(pass_row); previous_pass = pass_row["pass_root"]
    sources = sorted(records, key=lambda row: row["record"]["record_root"])
    catalog = build_review_evidence_catalog(subject_root=candidate, sources=sources)
    by_check = {source["record"]["check_id"]: source["record"] for source in records}
    families = [{"family_id": family, "status": "CLOSED", "recurrence_count": 2,
        "adjacent_surface_ids": ["catalog", "evaluator"],
        "direct_check_id": family_checks[family],
        "evidence_roots": [by_check[family_checks[family]]["record_root"]]}
        for family in FAMILIES]
    cases = [{"case_id": case, "status": "CLOSED",
        "direct_check_id": case_checks[case],
        "evidence_roots": [by_check[case_checks[case]]["record_root"]]}
        for case in CASES]
    attacks = []
    if include_attacks:
        attacks = [build_review_attack_observation(
            attack_id=attack, candidate_root=candidate,
            mutation_journal_root=mutation_journal["mutation_journal_root"],
            check_id=attack_checks[attack], expected_refusal_code="EXPECTED_REFUSAL",
            observed_refusal_code="EXPECTED_REFUSAL",
            evidence_roots=[by_check[attack_checks[attack]]["record_root"]])
            for attack in ATTACKS]
    return candidate, mutation_journal, sources, catalog, families, cases, attacks, pass_rows


def evaluate(data):
    candidate, mutation_journal, sources, catalog, families, cases, attacks, passes = data
    p = policy()
    return evaluate_review_convergence(
        policy=p, expected_policy_root=p["policy_root"],
        current_candidate_root=candidate, repair_round=2,
        mutation_journal=mutation_journal,
        expected_mutation_journal_root=mutation_journal["mutation_journal_root"],
        review_evidence_catalog=catalog, review_evidence_sources=sources,
        expected_review_evidence_catalog_root=catalog["catalog_root"],
        finding_families=families, acceptance_cases=cases,
        attack_observations=attacks, review_passes=passes)


class ReviewConvergenceTests(unittest.TestCase):
    def test_practice_registry_institutionalizes_review_convergence(self):
        registry = build_practice_registry()
        practice = {row["practice_id"]: row for row in registry["practices"]}["REVIEW_CONVERGENCE"]
        self.assertIn("POST_MUTATION_QUIET_WINDOW", practice["cm1"]["invariant_ids"])
        self.assertIn("SERIAL_REVIEW_TRICKLE", practice["cm1"]["prohibited_pattern_ids"])

    def test_contract_requires_resolved_evidence_and_derived_mutations(self):
        contract = review_convergence_contract()
        self.assertTrue(contract["cm1"]["all_closure_evidence_resolves_to_carried_producer_results"])
        self.assertTrue(contract["cm1"]["mutation_sequence_is_derived_from_append_only_journal"])
        self.assertFalse(contract["cm1"]["convergence_grants_authority"])

    def test_missing_attack_observations_hold_freeze(self):
        result = evaluate(fixture(include_attacks=False))
        self.assertEqual(result["phase"], "INTERNAL_ATTACK")
        self.assertFalse(result["freeze_eligible"])
        self.assertEqual(result["incomplete"]["attack_obligation_ids"], ATTACKS)

    def test_held_evaluation_injects_exact_next_boundary(self):
        result = evaluate(fixture(include_attacks=False))
        self.assertEqual(result["agent_context"]["variables"]["phase"], "INTERNAL_ATTACK")
        self.assertFalse(result["agent_context"]["variables"]["freeze_eligible"])
        self.assertIn("Attack completion requires carried observations; identifiers are not evidence.",
                      result["agent_context"]["context_lines"])

    def test_two_resolved_post_mutation_passes_can_freeze(self):
        result = evaluate(fixture())
        self.assertEqual(result["phase"], "FREEZE_READY")
        self.assertEqual(result["observed_quiet_passes"], 2)
        freeze = build_review_convergence_freeze(
            evaluation=result, expected_evaluation_root=result["evaluation_root"])
        self.assertEqual(freeze["frozen_candidate_root"], result["current_candidate_root"])
        admission = build_review_packaging_admission(
            freeze=freeze, expected_freeze_root=freeze["freeze_root"],
            package_purpose="INDEPENDENT_REVIEW")
        self.assertEqual(admission["frozen_candidate_root"], result["current_candidate_root"])
        self.assertFalse(admission["packaging_is_publication_authority"])

    def test_successor_packaging_refuses_without_exact_freeze(self):
        held = evaluate(fixture(include_attacks=False))
        with self.assertRaisesRegex(Refusal, "REVIEW_CONVERGENCE_FREEZE_HELD"):
            build_review_convergence_freeze(
                evaluation=held, expected_evaluation_root=held["evaluation_root"])

    def test_synthetic_or_unresolved_closure_evidence_refuses(self):
        data = list(fixture())
        data[5] = deepcopy(data[5])
        data[5][0]["evidence_roots"] = [r("literal.case-pass")]
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_ROOT_UNRESOLVED"):
            evaluate(tuple(data))

    def test_resealed_producer_swap_refuses_catalog_rederivation(self):
        data = list(fixture())
        data[2] = deepcopy(data[2])
        target = data[2][0]["record"]
        target["producer_artifact_root"] = r("foreign-producer")
        body = {key: value for key, value in target.items() if key != "record_root"}
        target["record_root"] = root(body)
        data[2].sort(key=lambda row: row["record"]["record_root"])
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_TOOL_SUPPORT_UNRESOLVED"):
            evaluate(tuple(data))

    def test_tool_support_denominator_is_required_at_convergence(self):
        data = list(fixture())
        data[2] = deepcopy(data[2])
        target = next(source for source in data[2]
                      if ".lane." in source["record"]["check_id"])
        target.pop("support_records")
        data[3] = build_review_evidence_catalog(
            subject_root=data[0], sources=data[2])
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_TOOL_SUPPORTS_REQUIRED"):
            evaluate(tuple(data))

    def test_command_support_swap_refuses(self):
        data = list(fixture())
        data[2] = deepcopy(data[2])
        source = data[2][0]
        command = next(row for row in source["support_records"]
                       if row["support_kind"] == "COMMAND")
        command["payload"]["command_id"] = "command.foreign"
        body = {key: value for key, value in command.items() if key != "support_root"}
        command["support_root"] = root(body)
        source["support_records"].sort(key=lambda row: row["support_root"])
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_TOOL_SUPPORT_UNRESOLVED"):
            evaluate(tuple(data))

    def test_mutation_sequence_injection_refuses(self):
        mutation = build_review_convergence_mutation(
            mutation_id="mutation.2", sequence=2,
            predecessor_candidate_root=r("baseline"), resulting_candidate_root=r("candidate"),
            predecessor_mutation_root=None, work_unit_root=r("work"),
            change_root=r("change"), evidence_root=r("evidence"))
        with self.assertRaisesRegex(Refusal, "REVIEW_MUTATION_SEQUENCE_INVALID"):
            build_review_convergence_mutation_journal(
                baseline_candidate_root=r("baseline"), mutations=[mutation])

    def test_timing_and_local_path_are_not_semantic_tool_inputs(self):
        first = tool("check.deterministic", r("subject"))
        second = tool("check.deterministic", r("subject"))
        self.assertEqual(first, second)
        self.assertNotIn("elapsed_ms", first["record"])
        self.assertNotIn("argv", first["record"])

    def test_resealed_evaluation_cannot_freeze(self):
        result = evaluate(fixture())
        bad = deepcopy(result); bad["current_candidate_root"] = r("other")
        with self.assertRaisesRegex(Refusal, "REVIEW_CONVERGENCE_EVALUATION_INVALID"):
            build_review_convergence_freeze(
                evaluation=bad, expected_evaluation_root=result["evaluation_root"])

    def test_attack_anchor_compound_swap_refuses(self):
        anchors = build_review_closure_anchors(
            subject_root=r("subject"), qualification_root=r("qualification"),
            evidence_catalog_root=r("catalog"), evidence_source_roots=[r("source")],
            review_plan_root=r("plan"), program_graph_root=r("graph"),
            program_status_root=r("status"))
        swapped = build_review_closure_anchors(
            subject_root=r("other-subject"), qualification_root=r("other-qualification"),
            evidence_catalog_root=anchors["evidence_catalog_root"],
            evidence_source_roots=anchors["evidence_source_roots"],
            review_plan_root=anchors["review_plan_root"],
            program_graph_root=anchors["program_graph_root"],
            program_status_root=anchors["program_status_root"])
        with self.assertRaisesRegex(Refusal, "REVIEW_ANCHOR_SET_INVALID"):
            validate_review_closure_anchors(
                swapped, expected_anchor_root=anchors["anchor_root"])

    def test_attack_denominator_shrink_refuses(self):
        data = fixture()
        original = policy()
        shrunken = build_review_convergence_policy(
            policy_id=original["policy_id"],
            baseline_subject_root=original["baseline_subject_root"],
            review_program_root=original["review_program_root"],
            program_graph_root=original["program_graph_root"],
            required_finding_family_ids=original["required_finding_family_ids"],
            required_acceptance_case_ids=original["required_acceptance_case_ids"],
            required_lane_ids=original["required_lane_ids"],
            required_attack_obligation_ids=original["required_attack_obligation_ids"][:-1],
            quiet_pass_window=original["quiet_pass_window"],
            maximum_repair_rounds=original["maximum_repair_rounds"])
        with self.assertRaisesRegex(Refusal, "REVIEW_CONVERGENCE_EXPECTED_POLICY_MISMATCH"):
            candidate, mutation_journal, sources, catalog, families, cases, attacks, passes = data
            evaluate_review_convergence(
                policy=shrunken, expected_policy_root=original["policy_root"],
                current_candidate_root=candidate, repair_round=2,
                mutation_journal=mutation_journal,
                expected_mutation_journal_root=mutation_journal["mutation_journal_root"],
                review_evidence_catalog=catalog, review_evidence_sources=sources,
                expected_review_evidence_catalog_root=catalog["catalog_root"],
                finding_families=families, acceptance_cases=cases,
                attack_observations=attacks, review_passes=passes)

    def test_attack_evidence_root_swap_refuses(self):
        data = list(fixture())
        data[5] = deepcopy(data[5])
        data[5][0]["evidence_roots"] = [r("swapped-evidence")]
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_ROOT_UNRESOLVED"):
            evaluate(tuple(data))

    def test_attack_producer_result_swap_refuses(self):
        data = list(fixture())
        data[2] = deepcopy(data[2])
        source = next(row for row in data[2]
                      if ".lane." in row["record"]["check_id"])
        output = next(row for row in source["support_records"]
                      if row["support_kind"] == "SEMANTIC_OUTPUT")
        output["payload"]["check_id"] = "foreign.check"
        body = {key: value for key, value in output.items() if key != "support_root"}
        output["support_root"] = root(body)
        source["support_records"].sort(key=lambda row: row["support_root"])
        with self.assertRaisesRegex(Refusal, "REVIEW_EVIDENCE_TOOL_SUPPORT_UNRESOLVED"):
            evaluate(tuple(data))


if __name__ == "__main__":
    unittest.main()
