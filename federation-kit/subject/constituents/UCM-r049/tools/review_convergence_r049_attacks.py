#!/usr/bin/env python3
"""Direct, typed r049 convergence attack denominator.

The functions here mutate product inputs and observe exact refusal or bounded
informational outcomes.  They do not infer an attack from a test name and they
do not grant authority.  The same denominator is used by the local saturation
campaign and by the builder-authored operator court.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any, Callable

from uclop.canonical import Refusal, root
from ucm.operator_controls import build_operator_case_result
from ucm.pippi_dashboard import project_dashboard_program_graph
from ucm.review_anchors import build_review_closure_anchors, validate_review_closure_anchors
from ucm.review_convergence import (
    build_review_attack_observation,
    build_review_convergence_mutation,
    build_review_convergence_mutation_journal,
    build_review_convergence_policy,
    evaluate_review_convergence,
)
from ucm.review_evidence import (
    build_review_evidence_support,
    build_review_tool_check,
    portable_review_command_argv,
    portable_review_producer_members,
)

from tests.test_focused_review_closure_r045 import graph_fixture
from tests.test_review_convergence import fixture, policy, r, tool


ATTACKS = (
    "attack.anchor-compound-swap",
    "attack.denominator-shrink",
    "attack.evidence-root-swap",
    "attack.local-anchor-self-attestation",
    "attack.mutation-sequence-injection",
    "attack.producer-result-swap",
    "attack.synthetic-closure-record",
    "attack.timing-path-root-variation",
)


def _expect_refusal(action: Callable[[], Any], code: str) -> tuple[str, str, str]:
    try:
        action()
    except Refusal as error:
        if error.code != code:
            raise Refusal("R049_ATTACK_WRONG_REFUSAL", detail=error.code) from error
        return code, error.code, root({"refusal_code": error.code, "path": error.path})
    raise Refusal("R049_ATTACK_REFUSAL_NOT_OBSERVED", detail=code)


def _anchor_compound_swap() -> tuple[str, str, str]:
    anchors = build_review_closure_anchors(
        subject_root=r("subject"), qualification_root=r("qualification"),
        evidence_catalog_root=r("catalog"), evidence_source_roots=[r("source")],
        review_plan_root=r("plan"), program_graph_root=r("graph"),
        program_status_root=r("status"))
    swapped = build_review_closure_anchors(
        subject_root=r("foreign-subject"), qualification_root=r("foreign-qualification"),
        evidence_catalog_root=anchors["evidence_catalog_root"],
        evidence_source_roots=anchors["evidence_source_roots"],
        review_plan_root=anchors["review_plan_root"],
        program_graph_root=anchors["program_graph_root"],
        program_status_root=anchors["program_status_root"])
    return _expect_refusal(lambda: validate_review_closure_anchors(
        swapped, expected_anchor_root=anchors["anchor_root"]),
        "REVIEW_ANCHOR_SET_INVALID")


def _denominator_shrink() -> tuple[str, str, str]:
    data = fixture(); original = policy()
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
    def action():
        candidate, journal, sources, catalog, families, cases, attacks, passes = data
        return evaluate_review_convergence(
            policy=shrunken, expected_policy_root=original["policy_root"],
            current_candidate_root=candidate, repair_round=2,
            mutation_journal=journal,
            expected_mutation_journal_root=journal["mutation_journal_root"],
            review_evidence_catalog=catalog, review_evidence_sources=sources,
            expected_review_evidence_catalog_root=catalog["catalog_root"],
            finding_families=families, acceptance_cases=cases,
            attack_observations=attacks, review_passes=passes)
    return _expect_refusal(action, "REVIEW_CONVERGENCE_EXPECTED_POLICY_MISMATCH")


def _evidence_root_swap() -> tuple[str, str, str]:
    data = list(fixture()); data[5] = deepcopy(data[5])
    data[5][0]["evidence_roots"] = [r("foreign-evidence")]
    return _expect_refusal(lambda: evaluate_fixture(tuple(data)),
                           "REVIEW_EVIDENCE_ROOT_UNRESOLVED")


def evaluate_fixture(data):
    from tests.test_review_convergence import evaluate
    return evaluate(data)


def _local_anchor_self_attestation() -> tuple[str, str, str]:
    graph, anchors = graph_fixture()
    projection = project_dashboard_program_graph(graph, anchors)
    observed = projection["anchor_status"]
    if observed != "UNANCHORED_INFORMATIONAL" or projection["closure_claim_permitted"]:
        raise Refusal("R049_LOCAL_ANCHOR_SELF_ATTESTATION_ACCEPTED")
    return "UNANCHORED_INFORMATIONAL", observed, projection["projection_root"]


def _mutation_sequence_injection() -> tuple[str, str, str]:
    mutation = build_review_convergence_mutation(
        mutation_id="mutation.injected", sequence=2,
        predecessor_candidate_root=r("baseline"), resulting_candidate_root=r("candidate"),
        predecessor_mutation_root=None, work_unit_root=r("work"),
        change_root=r("change"), evidence_root=r("evidence"))
    return _expect_refusal(lambda: build_review_convergence_mutation_journal(
        baseline_candidate_root=r("baseline"), mutations=[mutation]),
        "REVIEW_MUTATION_SEQUENCE_INVALID")


def _producer_result_swap() -> tuple[str, str, str]:
    data = list(fixture()); data[2] = deepcopy(data[2])
    source = next(row for row in data[2] if ".lane." in row["record"]["check_id"])
    output = next(row for row in source["support_records"]
                  if row["support_kind"] == "SEMANTIC_OUTPUT")
    output["payload"]["check_id"] = "foreign.check"
    output["support_root"] = root({key: value for key, value in output.items()
                                   if key != "support_root"})
    source["support_records"].sort(key=lambda row: row["support_root"])
    return _expect_refusal(lambda: evaluate_fixture(tuple(data)),
                           "REVIEW_EVIDENCE_TOOL_SUPPORT_UNRESOLVED")


def _synthetic_closure_record() -> tuple[str, str, str]:
    data = list(fixture()); data[5] = deepcopy(data[5])
    data[5][0]["evidence_roots"] = [r("literal-pass")]
    return _expect_refusal(lambda: evaluate_fixture(tuple(data)),
                           "REVIEW_EVIDENCE_ROOT_UNRESOLVED")


def _timing_path_root_variation() -> tuple[str, str, str]:
    first = portable_review_command_argv(
        ["C:/Users/first/Python/python.exe", "-B", "-m", "checks.portable"])
    second = portable_review_command_argv(
        ["D:/Users/second/Python/python.exe", "-B", "-m", "checks.portable"])
    if first != second or first[0] != "PYTHON":
        raise Refusal("R049_SEMANTIC_DIAGNOSTIC_SEPARATION_INVALID")
    try:
        build_review_evidence_support(
            support_kind="COMMAND", support_id="command.private-path",
            subject_root=r("subject"),
            payload={"command_id": "command.private-path",
                     "argv": ["PYTHON", "C:/Users/private/input.json"],
                     "working_directory_policy": "SUBJECT_ROOT",
                     "producer_artifact_root": r("producer")})
    except Refusal as error:
        if error.code != "REVIEW_EVIDENCE_HOST_PRIVATE_PATH":
            raise
    else:
        raise Refusal("R049_SEMANTIC_DIAGNOSTIC_SEPARATION_INVALID")
    observed = "SEMANTIC_ROOT_UNCHANGED"
    return observed, observed, root({"portable_argv": first})


ATTACK_FUNCTIONS = {
    "attack.anchor-compound-swap": _anchor_compound_swap,
    "attack.denominator-shrink": _denominator_shrink,
    "attack.evidence-root-swap": _evidence_root_swap,
    "attack.local-anchor-self-attestation": _local_anchor_self_attestation,
    "attack.mutation-sequence-injection": _mutation_sequence_injection,
    "attack.producer-result-swap": _producer_result_swap,
    "attack.synthetic-closure-record": _synthetic_closure_record,
    "attack.timing-path-root-variation": _timing_path_root_variation,
}


def run_attack_denominator(*, subject_root: str, mutation_journal_root: str,
                           producer_paths: list[Path],
                           producer_root: Path) -> dict[str, Any]:
    members = portable_review_producer_members(
        producer_paths, subject_path=producer_root)
    producer = build_review_evidence_support(
        support_kind="PRODUCER_ARTIFACT", support_id="producer.r049.attacks",
        subject_root=subject_root,
        payload={"members": members, "member_count": len(members)})
    environment = build_review_evidence_support(
        support_kind="ENVIRONMENT", support_id="environment.r049.pure-python",
        subject_root=subject_root,
        payload={"execution_mode": "PURE_DISPOSABLE_MUTATION", "network": False,
                 "external_effects": False})
    observations = []; sources = []; cases = []
    for attack_id in ATTACKS:
        expected, observed, direct_evidence_root = ATTACK_FUNCTIONS[attack_id]()
        check_id = "review.r049.attack." + attack_id.removeprefix("attack.")
        command_id = "review.r049.direct." + attack_id.removeprefix("attack.")
        command = build_review_evidence_support(
            support_kind="COMMAND", support_id=command_id, subject_root=subject_root,
            payload={"command_id": command_id,
                     "argv": portable_review_command_argv(
                         ["PYTHON", "DIRECT_PRODUCT_MUTATION", attack_id]),
                     "working_directory_policy": "SUBJECT_ROOT",
                     "producer_artifact_root": producer["support_root"]})
        output = build_review_evidence_support(
            support_kind="SEMANTIC_OUTPUT", support_id="output." + check_id,
            subject_root=subject_root,
            payload={"check_id": check_id, "exit_code": 0, "status": "PASS",
                     "attack_id": attack_id, "expected_code": expected,
                     "observed_code": observed,
                     "direct_evidence_root": direct_evidence_root})
        record = build_review_tool_check(
            check_id=check_id, subject_root=subject_root,
            producer_artifact_root=producer["support_root"], command_id=command_id,
            input_roots=[subject_root, mutation_journal_root],
            environment_roots=[environment["support_root"]], execution_ordinal=0,
            predecessor_execution_root=None, exit_code=0,
            semantic_output_root=output["support_root"])
        supports = sorted([producer, environment, command, output],
                          key=lambda row: row["support_root"])
        sources.append({"source_kind": "TOOL_CHECK", "record": record,
                        "support_records": supports})
        cases.append(build_operator_case_result(
            case_id=attack_id, status="PASS", expected_code=expected,
            observed_code=observed, evidence_root=output["support_root"]))
        observations.append(build_review_attack_observation(
            attack_id=attack_id, candidate_root=subject_root,
            mutation_journal_root=mutation_journal_root, check_id=check_id,
            expected_refusal_code=expected, observed_refusal_code=observed,
            evidence_roots=[record["record_root"]]))
    return {"attack_observations": observations,
            "review_evidence_sources": sorted(sources,
                key=lambda row: row["record"]["record_root"]),
            "case_results": cases}

