"""Evidence-resolving review-to-repair convergence gates for P/PPI.

Typed Review discovers and evaluates findings. Program Graph selects work.
This module joins their exact records at the freeze boundary. It is pure
computation: it executes no review, mutates no project, and grants no authority.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from uclop.canonical import exact_keys, require, require_root, root

from .pippi_global import BOUNDARY
from .pippi_tool_context import build_tool_response_context
from .review_evidence import (rederive_review_evidence_catalog,
                              resolve_review_check,
                              resolve_review_tool_execution)


CONTRACT_SCHEMA = "mosaic.ucm.review-convergence-contract.v0.2"
POLICY_SCHEMA = "mosaic.ucm.review-convergence-policy.v0.2"
MUTATION_SCHEMA = "mosaic.ucm.review-convergence-mutation.v0.1"
MUTATION_JOURNAL_SCHEMA = "mosaic.ucm.review-convergence-mutation-journal.v0.1"
ATTACK_SCHEMA = "mosaic.ucm.review-convergence-attack-observation.v0.1"
PASS_SCHEMA = "mosaic.ucm.review-convergence-pass.v0.2"
EVALUATION_SCHEMA = "mosaic.ucm.review-convergence-evaluation.v0.2"
FREEZE_SCHEMA = "mosaic.ucm.review-convergence-freeze.v0.2"
PACKAGING_ADMISSION_SCHEMA = "mosaic.ucm.review-packaging-admission.v0.1"

PHASES = (
    "DISCOVERY", "DEFECT_FAMILY_MAP", "SYSTEMIC_REPAIR", "INTERNAL_ATTACK",
    "REPAIRED_SUBJECT_QUIET_PASSES", "FREEZE_READY", "EXTERNAL_REVIEW", "TERMINAL",
)
FAMILY_DISPOSITIONS = {"UNCHANGED_CLOSED", "NEW", "BROADENED", "OPEN"}


def _identifier(value: Any, code: str) -> str:
    require(type(value) is str and value == value.strip() and 0 < len(value) <= 192
            and all(ch.isalnum() or ch in "._:-/@+" for ch in value), code)
    return value


def _ids(value: Any, code: str, *, allow_empty: bool = False) -> list[str]:
    require(type(value) is list and (allow_empty or bool(value)), code)
    result = [_identifier(row, code) for row in value]
    require(result == sorted(set(result)), code)
    return result


def _roots(value: Any, code: str, *, allow_empty: bool = False) -> list[str]:
    require(type(value) is list and (allow_empty or bool(value)), code)
    result = [require_root(row) for row in value]
    require(result == sorted(set(result)), code)
    return result


def _sealed(value: Any, *, schema: str, field: str, code: str) -> dict[str, Any]:
    require(type(value) is dict and value.get("schema") == schema, code)
    claimed = require_root(value.get(field))
    require(root({key: row for key, row in value.items() if key != field}) == claimed, code)
    return deepcopy(value)


def review_convergence_contract() -> dict[str, Any]:
    body = {
        "schema": CONTRACT_SCHEMA,
        "specification": {"phases": list(PHASES),
            "semantic_role": "REVIEW_FINDING_TO_REPAIRED_SUBJECT_FREEZE_GATE"},
        "cm1": {
            "all_closure_evidence_resolves_to_carried_producer_results": True,
            "all_finding_families_closed": True,
            "all_acceptance_cases_closed_by_direct_checks": True,
            "all_required_review_lanes_pass": True,
            "all_required_attack_obligations_have_observations": True,
            "mutation_sequence_is_derived_from_append_only_journal": True,
            "quiet_passes_follow_last_candidate_mutation": True,
            "quiet_passes_form_one_predecessor_chain": True,
            "new_or_broadened_finding_resets_quiet_window": True,
            "incomplete_coverage_refuses_freeze": True,
            "diagnostics_are_outside_semantic_roots": True,
            "successor_review_packaging_requires_freeze": True,
            "convergence_grants_authority": False,
        },
        "cm2": {"defect_families_rank_by_risk_then_recurrence": True,
                "maximum_repair_rounds_is_configurable": True,
                "ranking_never_overrides_cm1": True},
        "instance_configuration": {
            "baseline_subject_root_required": True,
            "current_candidate_root_required": True,
            "review_program_root_required": True,
            "program_graph_root_required": True,
            "external_evidence_catalog_root_required": True,
            "external_mutation_journal_root_required": True,
        },
        **BOUNDARY,
    }
    return {**body, "contract_root": root(body)}


def build_review_convergence_policy(*, policy_id: str, baseline_subject_root: str,
                                    review_program_root: str, program_graph_root: str,
                                    required_finding_family_ids: list[str],
                                    required_acceptance_case_ids: list[str],
                                    required_lane_ids: list[str],
                                    required_attack_obligation_ids: list[str],
                                    quiet_pass_window: int,
                                    maximum_repair_rounds: int) -> dict[str, Any]:
    require(type(quiet_pass_window) is int and 1 <= quiet_pass_window <= 20,
            "REVIEW_CONVERGENCE_QUIET_WINDOW_INVALID")
    require(type(maximum_repair_rounds) is int and 1 <= maximum_repair_rounds <= 100,
            "REVIEW_CONVERGENCE_REPAIR_BUDGET_INVALID")
    body = {
        "schema": POLICY_SCHEMA,
        "policy_id": _identifier(policy_id, "REVIEW_CONVERGENCE_POLICY_ID_INVALID"),
        "contract_root": review_convergence_contract()["contract_root"],
        "baseline_subject_root": require_root(baseline_subject_root),
        "review_program_root": require_root(review_program_root),
        "program_graph_root": require_root(program_graph_root),
        "required_finding_family_ids": _ids(required_finding_family_ids,
            "REVIEW_CONVERGENCE_FAMILY_DENOMINATOR_INVALID"),
        "required_acceptance_case_ids": _ids(required_acceptance_case_ids,
            "REVIEW_CONVERGENCE_CASE_DENOMINATOR_INVALID"),
        "required_lane_ids": _ids(required_lane_ids,
            "REVIEW_CONVERGENCE_LANE_DENOMINATOR_INVALID"),
        "required_attack_obligation_ids": _ids(required_attack_obligation_ids,
            "REVIEW_CONVERGENCE_ATTACK_DENOMINATOR_INVALID"),
        "quiet_pass_window": quiet_pass_window,
        "maximum_repair_rounds": maximum_repair_rounds,
        "freeze_before_eligibility_refused": True,
        "policy_grants_authority": False,
        **BOUNDARY,
    }
    return {**body, "policy_root": root(body)}


def validate_review_convergence_policy(value: Any) -> dict[str, Any]:
    item = exact_keys(value, {
        "schema", "policy_id", "contract_root", "baseline_subject_root",
        "review_program_root", "program_graph_root", "required_finding_family_ids",
        "required_acceptance_case_ids", "required_lane_ids",
        "required_attack_obligation_ids", "quiet_pass_window", "maximum_repair_rounds",
        "freeze_before_eligibility_refused", "policy_grants_authority",
        "standing", "authority_effect", "real_a5", "g0", "policy_root",
    })
    require(item["schema"] == POLICY_SCHEMA
            and item["contract_root"] == review_convergence_contract()["contract_root"]
            and item["freeze_before_eligibility_refused"] is True
            and item["policy_grants_authority"] is False
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "REVIEW_CONVERGENCE_POLICY_INVALID")
    rebuilt = build_review_convergence_policy(**{key: item[key] for key in (
        "policy_id", "baseline_subject_root", "review_program_root", "program_graph_root",
        "required_finding_family_ids", "required_acceptance_case_ids", "required_lane_ids",
        "required_attack_obligation_ids", "quiet_pass_window", "maximum_repair_rounds")})
    require(rebuilt == item, "REVIEW_CONVERGENCE_POLICY_INVALID")
    return deepcopy(item)


def build_review_convergence_mutation(*, mutation_id: str, sequence: int,
                                      predecessor_candidate_root: str,
                                      resulting_candidate_root: str,
                                      predecessor_mutation_root: str | None,
                                      work_unit_root: str, change_root: str,
                                      evidence_root: str) -> dict[str, Any]:
    require(type(sequence) is int and sequence >= 1, "REVIEW_MUTATION_SEQUENCE_INVALID")
    predecessor = (None if predecessor_mutation_root is None
                   else require_root(predecessor_mutation_root))
    body = {"schema": MUTATION_SCHEMA,
        "mutation_id": _identifier(mutation_id, "REVIEW_MUTATION_ID_INVALID"),
        "sequence": sequence,
        "predecessor_candidate_root": require_root(predecessor_candidate_root),
        "resulting_candidate_root": require_root(resulting_candidate_root),
        "predecessor_mutation_root": predecessor,
        "work_unit_root": require_root(work_unit_root),
        "change_root": require_root(change_root),
        "evidence_root": require_root(evidence_root), **BOUNDARY}
    require(body["predecessor_candidate_root"] != body["resulting_candidate_root"],
            "REVIEW_MUTATION_IDENTITY_UNCHANGED")
    return {**body, "mutation_root": root(body)}


def validate_review_convergence_mutation(value: Any) -> dict[str, Any]:
    item = _sealed(value, schema=MUTATION_SCHEMA, field="mutation_root",
                   code="REVIEW_MUTATION_INVALID")
    rebuilt = build_review_convergence_mutation(**{key: item[key] for key in (
        "mutation_id", "sequence", "predecessor_candidate_root", "resulting_candidate_root",
        "predecessor_mutation_root", "work_unit_root", "change_root", "evidence_root")})
    require(rebuilt == item, "REVIEW_MUTATION_INVALID")
    return item


def build_review_convergence_mutation_journal(*, baseline_candidate_root: str,
                                              mutations: list[dict[str, Any]]) -> dict[str, Any]:
    baseline = require_root(baseline_candidate_root)
    require(type(mutations) is list and bool(mutations), "REVIEW_MUTATION_JOURNAL_EMPTY")
    normalized = [validate_review_convergence_mutation(row) for row in mutations]
    require([row["sequence"] for row in normalized] == list(range(1, len(normalized) + 1)),
            "REVIEW_MUTATION_SEQUENCE_INVALID")
    expected_candidate = baseline
    predecessor = None
    for row in normalized:
        require(row["predecessor_candidate_root"] == expected_candidate
                and row["predecessor_mutation_root"] == predecessor,
                "REVIEW_MUTATION_CHAIN_INVALID")
        expected_candidate = row["resulting_candidate_root"]
        predecessor = row["mutation_root"]
    body = {"schema": MUTATION_JOURNAL_SCHEMA,
        "baseline_candidate_root": baseline,
        "current_candidate_root": expected_candidate,
        "mutation_count": len(normalized), "mutations": normalized,
        "head_mutation_root": predecessor, **BOUNDARY}
    return {**body, "mutation_journal_root": root(body)}


def validate_review_convergence_mutation_journal(value: Any,
                                                 *, expected_journal_root: str) -> dict[str, Any]:
    item = _sealed(value, schema=MUTATION_JOURNAL_SCHEMA, field="mutation_journal_root",
                   code="REVIEW_MUTATION_JOURNAL_INVALID")
    require(item["mutation_journal_root"] == require_root(expected_journal_root),
            "REVIEW_MUTATION_JOURNAL_EXPECTED_ROOT_MISMATCH")
    rebuilt = build_review_convergence_mutation_journal(
        baseline_candidate_root=item["baseline_candidate_root"], mutations=item["mutations"])
    require(rebuilt == item, "REVIEW_MUTATION_JOURNAL_INVALID")
    return item


def _family(raw: Any) -> dict[str, Any]:
    item = exact_keys(raw, {"family_id", "status", "recurrence_count",
        "adjacent_surface_ids", "direct_check_id", "evidence_roots"})
    require(item["status"] in {"OPEN", "CLOSED"}
            and type(item["recurrence_count"]) is int and item["recurrence_count"] >= 1,
            "REVIEW_CONVERGENCE_FAMILY_INVALID")
    surfaces = _ids(item["adjacent_surface_ids"], "REVIEW_CONVERGENCE_SURFACES_INVALID")
    evidence = _roots(item["evidence_roots"], "REVIEW_CONVERGENCE_FAMILY_EVIDENCE_INVALID",
                      allow_empty=True)
    if item["status"] == "CLOSED":
        check = _identifier(item["direct_check_id"], "REVIEW_CONVERGENCE_FAMILY_CHECK_INVALID")
        require(bool(evidence) and bool(surfaces), "REVIEW_CONVERGENCE_FAMILY_CLOSURE_UNPROVEN")
    else:
        require(item["direct_check_id"] is None and not evidence,
                "REVIEW_CONVERGENCE_OPEN_FAMILY_OVERCLAIM")
        check = None
    return {**item, "family_id": _identifier(item["family_id"],
        "REVIEW_CONVERGENCE_FAMILY_ID_INVALID"), "adjacent_surface_ids": surfaces,
        "direct_check_id": check, "evidence_roots": evidence}


def _case(raw: Any) -> dict[str, Any]:
    item = exact_keys(raw, {"case_id", "status", "direct_check_id", "evidence_roots"})
    require(item["status"] in {"OPEN", "CLOSED"}, "REVIEW_CONVERGENCE_CASE_INVALID")
    evidence = _roots(item["evidence_roots"], "REVIEW_CONVERGENCE_CASE_EVIDENCE_INVALID",
                      allow_empty=True)
    if item["status"] == "CLOSED":
        check = _identifier(item["direct_check_id"], "REVIEW_CONVERGENCE_CASE_CHECK_INVALID")
        require(bool(evidence), "REVIEW_CONVERGENCE_CASE_CLOSURE_UNPROVEN")
    else:
        require(item["direct_check_id"] is None and not evidence,
                "REVIEW_CONVERGENCE_OPEN_CASE_OVERCLAIM")
        check = None
    return {**item, "case_id": _identifier(item["case_id"],
        "REVIEW_CONVERGENCE_CASE_ID_INVALID"), "direct_check_id": check,
        "evidence_roots": evidence}


def build_review_attack_observation(*, attack_id: str, candidate_root: str,
                                    mutation_journal_root: str, check_id: str,
                                    expected_refusal_code: str,
                                    observed_refusal_code: str,
                                    evidence_roots: list[str]) -> dict[str, Any]:
    expected = _identifier(expected_refusal_code, "REVIEW_ATTACK_REFUSAL_CODE_INVALID")
    observed = _identifier(observed_refusal_code, "REVIEW_ATTACK_REFUSAL_CODE_INVALID")
    body = {"schema": ATTACK_SCHEMA,
        "attack_id": _identifier(attack_id, "REVIEW_ATTACK_ID_INVALID"),
        "candidate_root": require_root(candidate_root),
        "mutation_journal_root": require_root(mutation_journal_root),
        "check_id": _identifier(check_id, "REVIEW_ATTACK_CHECK_ID_INVALID"),
        "expected_refusal_code": expected, "observed_refusal_code": observed,
        "status": "PASS" if expected == observed else "FAIL",
        "evidence_roots": _roots(evidence_roots, "REVIEW_ATTACK_EVIDENCE_INVALID"),
        **BOUNDARY}
    return {**body, "observation_root": root(body)}


def _attack(value: Any) -> dict[str, Any]:
    item = _sealed(value, schema=ATTACK_SCHEMA, field="observation_root",
                   code="REVIEW_ATTACK_OBSERVATION_INVALID")
    rebuilt = build_review_attack_observation(**{key: item[key] for key in (
        "attack_id", "candidate_root", "mutation_journal_root", "check_id",
        "expected_refusal_code", "observed_refusal_code", "evidence_roots")})
    require(rebuilt == item, "REVIEW_ATTACK_OBSERVATION_INVALID")
    return item


def build_review_convergence_pass(*, pass_id: str, pass_sequence: int,
                                  predecessor_pass_root: str | None,
                                  candidate_root: str, mutation_journal_root: str,
                                  lane_observations: list[dict[str, Any]],
                                  family_observations: list[dict[str, Any]]) -> dict[str, Any]:
    require(type(pass_sequence) is int and pass_sequence >= 1,
            "REVIEW_CONVERGENCE_PASS_SEQUENCE_INVALID")
    predecessor = (None if predecessor_pass_root is None
                   else require_root(predecessor_pass_root))
    lanes = []
    for raw in lane_observations:
        item = exact_keys(raw, {"lane_id", "check_id", "evidence_roots"})
        lanes.append({"lane_id": _identifier(item["lane_id"], "REVIEW_CONVERGENCE_LANE_INVALID"),
                      "check_id": _identifier(item["check_id"], "REVIEW_CONVERGENCE_LANE_CHECK_INVALID"),
                      "evidence_roots": _roots(item["evidence_roots"],
                          "REVIEW_CONVERGENCE_LANE_EVIDENCE_INVALID")})
    lanes.sort(key=lambda row: row["lane_id"])
    require(len({row["lane_id"] for row in lanes}) == len(lanes),
            "REVIEW_CONVERGENCE_LANE_DUPLICATE")
    families = []
    for raw in family_observations:
        item = exact_keys(raw, {"family_id", "disposition", "check_id", "evidence_roots"})
        require(item["disposition"] in FAMILY_DISPOSITIONS,
                "REVIEW_CONVERGENCE_FAMILY_OBSERVATION_INVALID")
        families.append({"family_id": _identifier(item["family_id"],
            "REVIEW_CONVERGENCE_FAMILY_ID_INVALID"), "disposition": item["disposition"],
            "check_id": _identifier(item["check_id"], "REVIEW_CONVERGENCE_FAMILY_CHECK_INVALID"),
            "evidence_roots": _roots(item["evidence_roots"],
                "REVIEW_CONVERGENCE_FAMILY_EVIDENCE_INVALID")})
    families.sort(key=lambda row: row["family_id"])
    require(len({row["family_id"] for row in families}) == len(families),
            "REVIEW_CONVERGENCE_FAMILY_DUPLICATE")
    body = {"schema": PASS_SCHEMA,
        "pass_id": _identifier(pass_id, "REVIEW_CONVERGENCE_PASS_ID_INVALID"),
        "pass_sequence": pass_sequence, "predecessor_pass_root": predecessor,
        "candidate_root": require_root(candidate_root),
        "mutation_journal_root": require_root(mutation_journal_root),
        "lane_observations": lanes, "family_observations": families,
        "review_grants_authority": False, **BOUNDARY}
    return {**body, "pass_root": root(body)}


def _review_pass(value: Any) -> dict[str, Any]:
    item = _sealed(value, schema=PASS_SCHEMA, field="pass_root",
                   code="REVIEW_CONVERGENCE_PASS_INVALID")
    rebuilt = build_review_convergence_pass(**{key: item[key] for key in (
        "pass_id", "pass_sequence", "predecessor_pass_root", "candidate_root",
        "mutation_journal_root", "lane_observations", "family_observations")})
    require(rebuilt == item, "REVIEW_CONVERGENCE_PASS_INVALID")
    return item


def _resolve(catalog: dict[str, Any], catalog_root: str, subject: str,
             check_id: str, evidence_roots: list[str]) -> dict[str, Any]:
    return resolve_review_check(catalog=catalog, expected_catalog_root=catalog_root,
        expected_subject_root=subject, check_id=check_id, evidence_roots=evidence_roots,
        minimum_independence="BUILDER")


def evaluate_review_convergence(*, policy: dict[str, Any], expected_policy_root: str,
                                current_candidate_root: str, repair_round: int,
                                mutation_journal: dict[str, Any],
                                expected_mutation_journal_root: str,
                                review_evidence_catalog: dict[str, Any],
                                review_evidence_sources: list[dict[str, Any]],
                                expected_review_evidence_catalog_root: str,
                                finding_families: list[dict[str, Any]],
                                acceptance_cases: list[dict[str, Any]],
                                attack_observations: list[dict[str, Any]],
                                review_passes: list[dict[str, Any]]) -> dict[str, Any]:
    value = validate_review_convergence_policy(policy)
    require(value["policy_root"] == require_root(expected_policy_root),
            "REVIEW_CONVERGENCE_EXPECTED_POLICY_MISMATCH")
    candidate = require_root(current_candidate_root)
    require(type(repair_round) is int and 0 <= repair_round <= value["maximum_repair_rounds"],
            "REVIEW_CONVERGENCE_SEQUENCE_INVALID")
    catalog_root = require_root(expected_review_evidence_catalog_root)
    catalog = rederive_review_evidence_catalog(catalog=review_evidence_catalog,
        sources=review_evidence_sources, expected_catalog_root=catalog_root,
        expected_subject_root=candidate)
    journal = validate_review_convergence_mutation_journal(
        mutation_journal, expected_journal_root=expected_mutation_journal_root)
    require(journal["current_candidate_root"] == candidate,
            "REVIEW_MUTATION_CANDIDATE_MISMATCH")
    families = sorted((_family(row) for row in finding_families), key=lambda row: row["family_id"])
    cases = sorted((_case(row) for row in acceptance_cases), key=lambda row: row["case_id"])
    require([row["family_id"] for row in families] == value["required_finding_family_ids"],
            "REVIEW_CONVERGENCE_FAMILY_DENOMINATOR_MISMATCH")
    require([row["case_id"] for row in cases] == value["required_acceptance_case_ids"],
            "REVIEW_CONVERGENCE_CASE_DENOMINATOR_MISMATCH")
    for row in families:
        if row["status"] == "CLOSED":
            _resolve(catalog, catalog_root, candidate, row["direct_check_id"], row["evidence_roots"])
    for row in cases:
        if row["status"] == "CLOSED":
            _resolve(catalog, catalog_root, candidate, row["direct_check_id"], row["evidence_roots"])
    attacks = sorted((_attack(row) for row in attack_observations), key=lambda row: row["attack_id"])
    require(len({row["attack_id"] for row in attacks}) == len(attacks),
            "REVIEW_ATTACK_DUPLICATE")
    for row in attacks:
        require(row["candidate_root"] == candidate
                and row["mutation_journal_root"] == journal["mutation_journal_root"],
                "REVIEW_ATTACK_SUBJECT_MISMATCH")
        _resolve(catalog, catalog_root, candidate, row["check_id"], row["evidence_roots"])
    attack_ids = [row["attack_id"] for row in attacks if row["status"] == "PASS"]
    attacks_complete = attack_ids == value["required_attack_obligation_ids"]
    passes = [_review_pass(row) for row in review_passes]
    require(len({row["pass_id"] for row in passes}) == len(passes),
            "REVIEW_CONVERGENCE_PASS_DUPLICATE")
    expected_predecessor = None
    for index, row in enumerate(passes, start=1):
        require(row["pass_sequence"] == index
                and row["predecessor_pass_root"] == expected_predecessor,
                "REVIEW_CONVERGENCE_PASS_CHAIN_INVALID")
        expected_predecessor = row["pass_root"]
        require([obs["lane_id"] for obs in row["lane_observations"]]
                == value["required_lane_ids"], "REVIEW_CONVERGENCE_LANE_DENOMINATOR_MISMATCH")
        require([obs["family_id"] for obs in row["family_observations"]]
                == value["required_finding_family_ids"],
                "REVIEW_CONVERGENCE_PASS_FAMILY_DENOMINATOR_MISMATCH")
        for observation in row["lane_observations"]:
            match = _resolve(catalog, catalog_root, candidate, observation["check_id"],
                             observation["evidence_roots"])
            if match["source_kind"] == "TOOL_CHECK":
                execution = resolve_review_tool_execution(sources=review_evidence_sources,
                    check_id=observation["check_id"], evidence_root=match["evidence_root"])
                require(execution["record"]["invocation"]["execution_ordinal"] == row["pass_sequence"],
                        "REVIEW_CONVERGENCE_PASS_EXECUTION_ORDINAL_MISMATCH")
        for observation in row["family_observations"]:
            _resolve(catalog, catalog_root, candidate, observation["check_id"],
                     observation["evidence_roots"])
    quiet = 0
    for row in reversed(passes):
        if (row["candidate_root"] != candidate
                or row["mutation_journal_root"] != journal["mutation_journal_root"]
                or any(obs["disposition"] != "UNCHANGED_CLOSED"
                       for obs in row["family_observations"])):
            break
        quiet += 1
    families_closed = all(row["status"] == "CLOSED" for row in families)
    cases_closed = all(row["status"] == "CLOSED" for row in cases)
    lanes_pass = bool(passes) and [row["lane_id"] for row in passes[-1]["lane_observations"]] \
        == value["required_lane_ids"]
    quiet_complete = quiet >= value["quiet_pass_window"]
    freeze_eligible = all((families_closed, cases_closed, lanes_pass,
                           attacks_complete, quiet_complete))
    if not families_closed:
        phase = "SYSTEMIC_REPAIR"
    elif not cases_closed or not lanes_pass or not attacks_complete:
        phase = "INTERNAL_ATTACK"
    elif not quiet_complete:
        phase = "REPAIRED_SUBJECT_QUIET_PASSES"
    else:
        phase = "FREEZE_READY"
    incomplete = {
        "finding_family_ids": [row["family_id"] for row in families if row["status"] != "CLOSED"],
        "acceptance_case_ids": [row["case_id"] for row in cases if row["status"] != "CLOSED"],
        "lane_ids": ([] if lanes_pass else value["required_lane_ids"]),
        "attack_obligation_ids": ([] if attacks_complete else sorted(
            set(value["required_attack_obligation_ids"]) - set(attack_ids))),
        "quiet_passes_remaining": max(0, value["quiet_pass_window"] - quiet),
    }
    agent_context = build_tool_response_context(
        surface="EVALUATE_REVIEW_CONVERGENCE",
        rule_ids=sorted(["PROGRAM_GRAPH_DISCIPLINE", "TYPED_REVIEW_PROGRAM_DISCIPLINE",
                         "CONSTITUTIONAL_PRACTICE_REGISTRY"]),
        reason_codes=sorted(["REVIEW_CONVERGENCE_EVALUATED",
                             "FREEZE_ELIGIBLE" if freeze_eligible else "FREEZE_HELD"]),
        variables={"policy_root": value["policy_root"], "candidate_root": candidate,
                   "phase": phase, "repair_round": repair_round,
                   "mutation_sequence": journal["mutation_count"],
                   "quiet_passes": quiet, "freeze_eligible": freeze_eligible},
        context_lines=[
            "Do not package or dispatch a frozen successor while convergence is held.",
            "Resolve every closure through the externally anchored evidence catalog.",
            "Attack completion requires carried observations; identifiers are not evidence.",
            "Quiet passes must form a post-mutation predecessor chain on exact bytes.",
        ], source_roots=sorted({value["contract_root"], value["policy_root"],
                               candidate, catalog_root, journal["mutation_journal_root"]}))
    body = {"schema": EVALUATION_SCHEMA,
        "policy_root": value["policy_root"],
        "baseline_subject_root": value["baseline_subject_root"],
        "current_candidate_root": candidate,
        "mutation_journal_root": journal["mutation_journal_root"],
        "mutation_sequence": journal["mutation_count"],
        "review_evidence_catalog_root": catalog_root,
        "repair_round": repair_round, "phase": phase,
        "finding_families": families, "acceptance_cases": cases,
        "attack_observations": attacks, "review_passes": passes,
        "observed_quiet_passes": quiet, "freeze_eligible": freeze_eligible,
        "incomplete": incomplete, "evaluation_grants_authority": False,
        "agent_context": agent_context, **BOUNDARY}
    return {**body, "evaluation_root": root(body)}


def build_review_convergence_freeze(*, evaluation: dict[str, Any],
                                    expected_evaluation_root: str) -> dict[str, Any]:
    item = _sealed(evaluation, schema=EVALUATION_SCHEMA, field="evaluation_root",
                   code="REVIEW_CONVERGENCE_EVALUATION_INVALID")
    require(item["evaluation_root"] == require_root(expected_evaluation_root),
            "REVIEW_CONVERGENCE_EVALUATION_INVALID")
    require(item.get("freeze_eligible") is True and item.get("phase") == "FREEZE_READY",
            "REVIEW_CONVERGENCE_FREEZE_HELD")
    freeze_body = {"schema": FREEZE_SCHEMA, "policy_root": item["policy_root"],
        "evaluation_root": item["evaluation_root"],
        "baseline_subject_root": item["baseline_subject_root"],
        "frozen_candidate_root": item["current_candidate_root"],
        "mutation_journal_root": item["mutation_journal_root"],
        "mutation_sequence": item["mutation_sequence"],
        "repair_round": item["repair_round"],
        "observed_quiet_passes": item["observed_quiet_passes"],
        "freeze_grants_authority": False, **BOUNDARY}
    return {**freeze_body, "freeze_root": root(freeze_body)}


def build_review_packaging_admission(*, freeze: dict[str, Any],
                                     expected_freeze_root: str,
                                     package_purpose: str) -> dict[str, Any]:
    """Admit packaging only after the exact candidate reached FREEZE_READY.

    This is an informational construction boundary, not publication or
    dispatch authority.  Diagnostic packets for a held subject must use a
    separately labelled diagnostic schema and cannot call this function.
    """
    item = _sealed(freeze, schema=FREEZE_SCHEMA, field="freeze_root",
                   code="REVIEW_CONVERGENCE_FREEZE_INVALID")
    require(item["freeze_root"] == require_root(expected_freeze_root),
            "REVIEW_CONVERGENCE_FREEZE_INVALID")
    purpose = _identifier(package_purpose, "REVIEW_PACKAGING_PURPOSE_INVALID")
    body = {"schema": PACKAGING_ADMISSION_SCHEMA,
            "package_purpose": purpose,
            "freeze_root": item["freeze_root"],
            "frozen_candidate_root": item["frozen_candidate_root"],
            "evaluation_root": item["evaluation_root"],
            "packaging_is_publication_authority": False,
            **BOUNDARY}
    return {**body, "admission_root": root(body)}
