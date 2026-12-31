"""Pure, non-authorizing qualification-orchestration records.

The module institutionalizes the deterministic shape shared by qualification
campaigns while leaving validators, resource-lock providers, host effects, and
application semantics outside UCM.  No builder acquires a lock, dispatches an
effect, grants G1, accepts a product, or qualifies a release.
"""
from __future__ import annotations

from copy import deepcopy
import re
from typing import Any

from uclop.canonical import exact_keys, require, root
from uclop.custody import public_key_root, verify_asymmetric

from .system import BOUNDARY


HEX64 = re.compile(r"[0-9a-f]{64}\Z")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]*\Z")
CASE_PHASES = ("PREFLIGHT", "OBSERVE", "EFFECT", "NEGATIVE", "RESTORE", "CLEANUP")
OPERATION_CLASSES = ("PURE", "OBSERVATION", "MUTATION")
RETRY_CLASSES = ("PURE_RECOMPUTE", "FRESH_OBSERVATION_BOUNDED", "MUTATION_RECONCILE_ONLY")
CASE_OUTCOMES = ("PASS", "FAIL", "UNKNOWN", "SKIPPED")
RESTORATION_OUTCOMES = ("NOT_APPLICABLE", "PASS", "FAIL", "UNKNOWN")
LEASE_TERMINAL_STATUSES = ("RELEASED", "LOST_OR_UNCERTAIN", "RESTORATION_PENDING")
VALIDATOR_VERDICT_DOMAIN = "MOSAIC_UCM_QUALIFICATION_VALIDATOR_VERDICT_V1"
LEASE_ACQUISITION_DOMAIN = "MOSAIC_UCM_QUALIFICATION_LEASE_ACQUISITION_V1"
LEASE_TERMINAL_DOMAIN = "MOSAIC_UCM_QUALIFICATION_LEASE_TERMINAL_V1"


def _sha(value: Any, code: str) -> str:
    require(type(value) is str and HEX64.fullmatch(value) is not None, code)
    return value


def _identifier(value: Any, code: str) -> str:
    require(type(value) is str and 0 < len(value) <= 192
            and IDENTIFIER.fullmatch(value) is not None, code)
    return value


def _relative_path(value: Any, code: str) -> str:
    require(type(value) is str and value and len(value.encode("utf-8")) <= 4096
            and not value.startswith("/") and "\\" not in value and "//" not in value
            and all(part not in {"", ".", ".."} for part in value.split("/"))
            and re.fullmatch(r"[A-Za-z0-9._ /-]+", value) is not None, code)
    return value


def _rooted(body: dict[str, Any], field: str) -> dict[str, Any]:
    return {**body, field: root(body)}


def _validate_rooted(value: Any, *, schema: str, root_field: str,
                     fields: set[str], code: str) -> dict[str, Any]:
    item = exact_keys(value, fields | {root_field})
    body = {key: deepcopy(child) for key, child in item.items() if key != root_field}
    require(item["schema"] == schema and item[root_field] == root(body), code)
    return deepcopy(item)


def _sorted_identifiers(values: Any, code: str, *, allow_empty: bool = False) -> list[str]:
    require(type(values) is list and (allow_empty or bool(values)), code)
    result = [_identifier(value, code) for value in values]
    require(result == sorted(set(result)), code)
    return result


def _sorted_roots(values: Any, code: str, *, allow_empty: bool = False) -> list[str]:
    require(type(values) is list and (allow_empty or bool(values)), code)
    result = [_sha(value, code) for value in values]
    require(result == sorted(set(result)), code)
    return result


def _authority(value: Any) -> dict[str, Any]:
    item = exact_keys(value, {"schema", "standing", "authority_effect", "real_a5", "g0",
                              "execution_authorized", "campaign_advance_authorized"})
    require(item["schema"] == "mosaic.ucm.qualification-authority-ceiling.v0.1"
            and item["standing"] == "INFORMATION_ONLY"
            and item["authority_effect"] == "NONE"
            and item["real_a5"] is False and item["g0"] == "CLOSED"
            and item["execution_authorized"] is False
            and item["campaign_advance_authorized"] is False,
            "QUALIFICATION_AUTHORITY_CEILING_REFUSED")
    return deepcopy(item)


def _validators(value: Any) -> dict[str, dict[str, str]]:
    require(type(value) is dict and bool(value), "QUALIFICATION_VALIDATOR_REGISTRY_REFUSED")
    normalized: dict[str, dict[str, str]] = {}
    for validator_id, raw in sorted(value.items()):
        key = _identifier(validator_id, "QUALIFICATION_VALIDATOR_REGISTRY_REFUSED")
        row = exact_keys(raw, {"validator_root", "validator_policy_root", "verdict_schema",
                               "validator_key_root", "validator_public_key_hex"})
        _sha(row["validator_root"], "QUALIFICATION_VALIDATOR_REGISTRY_REFUSED")
        _sha(row["validator_policy_root"], "QUALIFICATION_VALIDATOR_REGISTRY_REFUSED")
        _sha(row["validator_key_root"], "QUALIFICATION_VALIDATOR_REGISTRY_REFUSED")
        require(public_key_root(row["validator_public_key_hex"]) == row["validator_key_root"],
                "QUALIFICATION_VALIDATOR_KEY_REFUSED")
        _identifier(row["verdict_schema"], "QUALIFICATION_VALIDATOR_REGISTRY_REFUSED")
        normalized[key] = deepcopy(row)
    return normalized


def _lease_authority(value: Any) -> dict[str, str]:
    item = exact_keys(value, {"authority_id", "authority_root", "key_root",
                              "public_key_hex", "policy_root"})
    _identifier(item["authority_id"], "QUALIFICATION_LEASE_AUTHORITY_REFUSED")
    for field in ("authority_root", "key_root", "policy_root"):
        _sha(item[field], "QUALIFICATION_LEASE_AUTHORITY_REFUSED")
    require(public_key_root(item["public_key_hex"]) == item["key_root"],
            "QUALIFICATION_LEASE_AUTHORITY_REFUSED")
    return deepcopy(item)


def _case(raw: Any) -> dict[str, Any]:
    item = exact_keys(raw, {
        "case_id", "sequence", "phase", "operation_class", "retry_class",
        "subject_root", "validator_id", "measurement_ids", "coverage_dimensions",
        "depends_on_case_ids", "restoration_required", "effect_operation_budget",
        "dispatch_budget",
    })
    _identifier(item["case_id"], "QUALIFICATION_CASE_ID_REFUSED")
    require(type(item["sequence"]) is int and item["sequence"] >= 1,
            "QUALIFICATION_CASE_SEQUENCE_REFUSED")
    require(item["phase"] in CASE_PHASES and item["operation_class"] in OPERATION_CLASSES,
            "QUALIFICATION_CASE_CLASS_REFUSED")
    require(item["retry_class"] in RETRY_CLASSES, "QUALIFICATION_CASE_RETRY_REFUSED")
    expected_retry = {
        "PURE": "PURE_RECOMPUTE",
        "OBSERVATION": "FRESH_OBSERVATION_BOUNDED",
        "MUTATION": "MUTATION_RECONCILE_ONLY",
    }[item["operation_class"]]
    require(item["retry_class"] == expected_retry, "QUALIFICATION_CASE_RETRY_REFUSED")
    _sha(item["subject_root"], "QUALIFICATION_CASE_SUBJECT_REFUSED")
    _identifier(item["validator_id"], "QUALIFICATION_CASE_VALIDATOR_REFUSED")
    measurements = _sorted_identifiers(item["measurement_ids"],
                                       "QUALIFICATION_CASE_MEASUREMENTS_REFUSED")
    dependencies = _sorted_identifiers(item["depends_on_case_ids"],
                                       "QUALIFICATION_CASE_DEPENDENCIES_REFUSED",
                                       allow_empty=True)
    require(type(item["coverage_dimensions"]) is dict and bool(item["coverage_dimensions"]),
            "QUALIFICATION_CASE_DIMENSIONS_REFUSED")
    dimensions: dict[str, str] = {}
    for key, value in sorted(item["coverage_dimensions"].items()):
        dimensions[_identifier(key, "QUALIFICATION_CASE_DIMENSIONS_REFUSED")] = _identifier(
            value, "QUALIFICATION_CASE_DIMENSIONS_REFUSED")
    restoration = item["restoration_required"]
    effect_budget = item["effect_operation_budget"]
    dispatch_budget = item["dispatch_budget"]
    require(type(restoration) is bool and type(effect_budget) is int and effect_budget >= 0
            and type(dispatch_budget) is int and dispatch_budget >= 0,
            "QUALIFICATION_CASE_EFFECT_BUDGET_REFUSED")
    if item["operation_class"] != "MUTATION":
        require(not restoration and effect_budget == 0 and dispatch_budget == 0,
                "QUALIFICATION_CASE_EFFECT_BUDGET_REFUSED")
    else:
        minimum = 2 if restoration else 1
        require(effect_budget >= minimum and 1 <= dispatch_budget <= effect_budget,
                "QUALIFICATION_CASE_EFFECT_BUDGET_REFUSED")
    return {
        **deepcopy(item), "measurement_ids": measurements,
        "coverage_dimensions": dimensions, "depends_on_case_ids": dependencies,
        "expected_outcome": "PASS",
    }


def build_qualification_run_contract(*, lane_id: str, lane_version: str,
                                     lane_root: str, run_id: str,
                                     acceptance_case_id: str,
                                     acceptance_case_root: str,
                                     direct_closure_check_id: str,
                                     checkpoint_root: str, plan_root: str,
                                     fixture_root: str, runner_root: str,
                                     pippi_turn_opening_root: str,
                                     authority_ceiling: dict[str, Any],
                                     lease_authority: dict[str, Any],
                                     validators: dict[str, Any],
                                     resource_keys: list[str],
                                     cases: list[dict[str, Any]]) -> dict[str, Any]:
    for value in (lane_root, acceptance_case_root, checkpoint_root, plan_root,
                  fixture_root, runner_root, pippi_turn_opening_root):
        _sha(value, "QUALIFICATION_RUN_ROOT_REFUSED")
    for value, code in (
        (lane_id, "QUALIFICATION_LANE_ID_REFUSED"),
        (lane_version, "QUALIFICATION_LANE_VERSION_REFUSED"),
        (run_id, "QUALIFICATION_RUN_ID_REFUSED"),
        (acceptance_case_id, "QUALIFICATION_ACCEPTANCE_CASE_REFUSED"),
        (direct_closure_check_id, "QUALIFICATION_CLOSURE_CHECK_REFUSED"),
    ):
        _identifier(value, code)
    ceiling = _authority(authority_ceiling)
    lease_issuer = _lease_authority(lease_authority)
    validator_rows = _validators(validators)
    resources = _sorted_identifiers(resource_keys, "QUALIFICATION_RESOURCE_KEYS_REFUSED")
    require(type(cases) is list and bool(cases), "QUALIFICATION_CASE_DENOMINATOR_REFUSED")
    normalized = [_case(value) for value in cases]
    require([row["sequence"] for row in normalized] == list(range(1, len(normalized) + 1)),
            "QUALIFICATION_CASE_SEQUENCE_REFUSED")
    case_ids = [row["case_id"] for row in normalized]
    require(len(case_ids) == len(set(case_ids)), "QUALIFICATION_CASE_DENOMINATOR_REFUSED")
    positions = {case_id: index for index, case_id in enumerate(case_ids)}
    for index, row in enumerate(normalized):
        require(row["validator_id"] in validator_rows, "QUALIFICATION_CASE_VALIDATOR_REFUSED")
        require(all(dependency in positions and positions[dependency] < index
                    for dependency in row["depends_on_case_ids"]),
                "QUALIFICATION_CASE_DEPENDENCIES_REFUSED")
    graph_rows = [{"case_id": row["case_id"], "sequence": row["sequence"],
                   "depends_on_case_ids": row["depends_on_case_ids"], "phase": row["phase"]}
                  for row in normalized]
    body = {
        "schema": "mosaic.ucm.qualification-run-contract.v0.1",
        "lane_id": lane_id, "lane_version": lane_version, "lane_root": lane_root,
        "run_id": run_id, "acceptance_case_id": acceptance_case_id,
        "acceptance_case_root": acceptance_case_root,
        "direct_closure_check_id": direct_closure_check_id,
        "checkpoint_root": checkpoint_root, "plan_root": plan_root,
        "fixture_root": fixture_root, "runner_root": runner_root,
        "pippi_turn_opening_root": pippi_turn_opening_root,
        "authority_ceiling": ceiling, "lease_authority": lease_issuer,
        "validators": validator_rows,
        "resource_keys": resources, "cases": normalized,
        "case_ids": case_ids, "case_denominator": len(normalized),
        "execution_graph_root": root(graph_rows),
        "maximum_host_effect_operations": sum(row["effect_operation_budget"] for row in normalized),
        "maximum_dispatches": sum(row["dispatch_budget"] for row in normalized),
        "fixture_scope": "DISPOSABLE_NO_PRODUCER_LINEAGE",
        "lease_scope": "ENTIRE_RUN_THROUGH_RESTORE_AND_RESULT_SEAL",
        "automatic_retries": 0,
        "unknown_mutation_policy": "RECONCILE_WITHOUT_REDISPATCH",
        "result_seal_required_before_campaign_advance": True,
        "execution_authorized": False, "campaign_advance_authorized": False,
        **BOUNDARY,
    }
    return _rooted(body, "run_contract_root")


def validate_qualification_run_contract(value: Any) -> dict[str, Any]:
    fields = {
        "schema", "lane_id", "lane_version", "lane_root", "run_id",
        "acceptance_case_id", "acceptance_case_root", "direct_closure_check_id",
        "checkpoint_root", "plan_root", "fixture_root", "runner_root",
        "pippi_turn_opening_root", "authority_ceiling", "lease_authority",
        "validators", "resource_keys",
        "cases", "case_ids", "case_denominator", "execution_graph_root",
        "maximum_host_effect_operations", "maximum_dispatches", "fixture_scope",
        "lease_scope", "automatic_retries", "unknown_mutation_policy",
        "result_seal_required_before_campaign_advance", "execution_authorized",
        "campaign_advance_authorized", "standing", "authority_effect", "real_a5", "g0",
    }
    item = _validate_rooted(value, schema="mosaic.ucm.qualification-run-contract.v0.1",
                            root_field="run_contract_root", fields=fields,
                            code="QUALIFICATION_RUN_CONTRACT_REFUSED")
    rebuilt = build_qualification_run_contract(
        lane_id=item["lane_id"], lane_version=item["lane_version"], lane_root=item["lane_root"],
        run_id=item["run_id"], acceptance_case_id=item["acceptance_case_id"],
        acceptance_case_root=item["acceptance_case_root"],
        direct_closure_check_id=item["direct_closure_check_id"],
        checkpoint_root=item["checkpoint_root"], plan_root=item["plan_root"],
        fixture_root=item["fixture_root"], runner_root=item["runner_root"],
        pippi_turn_opening_root=item["pippi_turn_opening_root"],
        authority_ceiling=item["authority_ceiling"], lease_authority=item["lease_authority"],
        validators=item["validators"],
        resource_keys=item["resource_keys"],
        cases=[{key: child for key, child in case.items() if key != "expected_outcome"}
               for case in item["cases"]])
    require(rebuilt == item, "QUALIFICATION_RUN_CONTRACT_REFUSED")
    return item


def _validate_acquisition(contract: dict[str, Any], value: Any) -> dict[str, Any]:
    envelope = _validate_rooted(
        value, schema="mosaic.ucm.qualification-lease-acquisition.v0.1",
        root_field="receipt_root", fields={"schema", "signed_receipt"},
        code="QUALIFICATION_LEASE_ACQUISITION_REFUSED")
    signed = envelope["signed_receipt"]
    authority = contract["lease_authority"]
    verified_body = verify_asymmetric(
        signed, LEASE_ACQUISITION_DOMAIN,
        expected_key_root=authority["key_root"],
        public_key_hex=authority["public_key_hex"])
    fields = {
        "schema", "run_contract_root", "run_id", "lease_id", "holder_identity_root",
        "fixture_lock_root", "resource_lock_roots", "lease_policy_root",
        "acquired_at_ns", "not_after_ns", "status", "standing", "authority_effect",
        "real_a5", "g0",
    }
    item = exact_keys(verified_body, fields)
    require(item["schema"] == "mosaic.ucm.qualification-lease-acquisition-body.v0.1",
            "QUALIFICATION_LEASE_ACQUISITION_REFUSED")
    require(item["run_contract_root"] == contract["run_contract_root"]
            and item["run_id"] == contract["run_id"]
            and item["status"] == "ACQUIRED"
            and item["lease_policy_root"] == authority["policy_root"]
            and item["authority_effect"] == "NONE"
            and item["standing"] == "INFORMATION_ONLY" and item["real_a5"] is False
            and item["g0"] == "CLOSED", "QUALIFICATION_LEASE_ACQUISITION_REFUSED")
    _identifier(item["lease_id"], "QUALIFICATION_LEASE_ACQUISITION_REFUSED")
    for key in ("holder_identity_root", "fixture_lock_root", "lease_policy_root"):
        _sha(item[key], "QUALIFICATION_LEASE_ACQUISITION_REFUSED")
    require(type(item["resource_lock_roots"]) is dict
            and set(item["resource_lock_roots"]) == set(contract["resource_keys"]),
            "QUALIFICATION_RESOURCE_LOCK_SET_REFUSED")
    for value in item["resource_lock_roots"].values():
        _sha(value, "QUALIFICATION_RESOURCE_LOCK_ROOT_REFUSED")
    require(type(item["acquired_at_ns"]) is int and item["acquired_at_ns"] >= 0
            and type(item["not_after_ns"]) is int
            and item["not_after_ns"] > item["acquired_at_ns"],
            "QUALIFICATION_LEASE_FRESHNESS_REFUSED")
    return {**deepcopy(item), "receipt_root": envelope["receipt_root"],
            "signed_receipt": deepcopy(signed)}


def build_qualification_run_lease(*, contract: dict[str, Any],
                                  acquisition_receipt: dict[str, Any]) -> dict[str, Any]:
    run = validate_qualification_run_contract(contract)
    acquisition = _validate_acquisition(run, acquisition_receipt)
    body = {
        "schema": "mosaic.ucm.qualification-run-lease.v0.1",
        "run_contract_root": run["run_contract_root"], "run_id": run["run_id"],
        "lease_id": acquisition["lease_id"],
        "holder_identity_root": acquisition["holder_identity_root"],
        "acquisition_receipt": deepcopy(acquisition_receipt),
        "fixture_lock_root": acquisition["fixture_lock_root"],
        "resource_lock_roots": deepcopy(acquisition["resource_lock_roots"]),
        "lease_policy_root": acquisition["lease_policy_root"],
        "acquired_at_ns": acquisition["acquired_at_ns"],
        "not_after_ns": acquisition["not_after_ns"], "status": "HELD",
        "scope": "ENTIRE_RUN_THROUGH_RESTORE_AND_RESULT_SEAL",
        "transferable": False, "automatic_reacquisition_allowed": False,
        "new_run_id_after_unknown_allowed": False, "effect_authorized": False,
        "campaign_advance_authorized": False, **BOUNDARY,
    }
    return _rooted(body, "run_lease_root")


def validate_qualification_run_lease(contract: Any, value: Any) -> dict[str, Any]:
    run = validate_qualification_run_contract(contract)
    fields = {
        "schema", "run_contract_root", "run_id", "lease_id", "holder_identity_root",
        "acquisition_receipt", "fixture_lock_root", "resource_lock_roots",
        "lease_policy_root", "acquired_at_ns", "not_after_ns", "status", "scope", "transferable",
        "automatic_reacquisition_allowed", "new_run_id_after_unknown_allowed",
        "effect_authorized", "campaign_advance_authorized", "standing",
        "authority_effect", "real_a5", "g0",
    }
    item = _validate_rooted(value, schema="mosaic.ucm.qualification-run-lease.v0.1",
                            root_field="run_lease_root", fields=fields,
                            code="QUALIFICATION_RUN_LEASE_REFUSED")
    rebuilt = build_qualification_run_lease(contract=run,
                                             acquisition_receipt=item["acquisition_receipt"])
    require(rebuilt == item, "QUALIFICATION_RUN_LEASE_REFUSED")
    return item


def _validate_verdict(contract: dict[str, Any], value: Any) -> dict[str, Any]:
    envelope = _validate_rooted(
        value, schema="mosaic.ucm.qualification-validator-verdict.v0.1",
        root_field="verdict_root", fields={"schema", "signed_verdict"},
        code="QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    require(type(envelope["signed_verdict"]) is dict,
            "QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    signed = envelope["signed_verdict"]
    signed_keys = exact_keys(signed, {"body", "body_root", "signature", "key_root",
                                      "signature_algorithm"})
    candidate_body = signed_keys["body"]
    require(type(candidate_body) is dict, "QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    candidate_case_id = candidate_body.get("case_id")
    cases = {row["case_id"]: row for row in contract["cases"]}
    require(candidate_case_id in cases, "QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    candidate_case = cases[candidate_case_id]
    validator = contract["validators"][candidate_case["validator_id"]]
    verified_body = verify_asymmetric(
        signed, VALIDATOR_VERDICT_DOMAIN,
        expected_key_root=validator["validator_key_root"],
        public_key_hex=validator["validator_public_key_hex"])
    fields = {
        "schema", "run_contract_root", "run_id", "case_id", "validator_id",
        "validator_root", "validator_policy_root", "invocation_root",
        "observed_fixture_root", "measurement_roots", "raw_custody_roots",
        "operation_instance_roots", "outcome", "restoration_outcome",
        "acceptance_granted", "campaign_advance_authorized", "standing",
        "authority_effect", "real_a5", "g0",
    }
    item = exact_keys(verified_body, fields)
    require(item["schema"] == "mosaic.ucm.qualification-validator-verdict-body.v0.1",
            "QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    require(item["run_contract_root"] == contract["run_contract_root"]
            and item["run_id"] == contract["run_id"],
            "QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    case = cases[item["case_id"]]
    require(item["validator_id"] == case["validator_id"]
            and item["validator_root"] == validator["validator_root"]
            and item["validator_policy_root"] == validator["validator_policy_root"]
            and validator["verdict_schema"] == envelope["schema"]
            and item["outcome"] in CASE_OUTCOMES
            and item["restoration_outcome"] in RESTORATION_OUTCOMES,
            "QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    _sha(item["invocation_root"], "QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    _sha(item["observed_fixture_root"], "QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    require(type(item["measurement_roots"]) is dict
            and set(item["measurement_roots"]) == set(case["measurement_ids"]),
            "QUALIFICATION_CASE_RESULT_MEASUREMENTS_REFUSED")
    for value in item["measurement_roots"].values():
        _sha(value, "QUALIFICATION_CASE_RESULT_MEASUREMENTS_REFUSED")
    custody = _sorted_roots(item["raw_custody_roots"],
                            "QUALIFICATION_CASE_RESULT_CUSTODY_REFUSED",
                            allow_empty=case["operation_class"] == "PURE")
    operations = _sorted_roots(item["operation_instance_roots"],
                               "QUALIFICATION_CASE_RESULT_OPERATIONS_REFUSED",
                               allow_empty=case["operation_class"] != "MUTATION")
    if case["operation_class"] == "MUTATION":
        if item["outcome"] == "PASS":
            valid_count = len(operations) == case["dispatch_budget"]
        elif item["outcome"] == "UNKNOWN":
            valid_count = 1 <= len(operations) <= case["dispatch_budget"]
        else:
            valid_count = len(operations) <= case["dispatch_budget"]
        require(valid_count, "QUALIFICATION_CASE_RESULT_OPERATIONS_REFUSED")
    else:
        require(not operations, "QUALIFICATION_CASE_RESULT_OPERATIONS_REFUSED")
    if case["restoration_required"]:
        if item["outcome"] == "PASS":
            require(item["restoration_outcome"] == "PASS"
                    and item["observed_fixture_root"] == contract["fixture_root"],
                    "QUALIFICATION_CASE_RESULT_RESTORATION_REFUSED")
    else:
        require(item["restoration_outcome"] == "NOT_APPLICABLE",
                "QUALIFICATION_CASE_RESULT_RESTORATION_REFUSED")
    require(item["acceptance_granted"] is False
            and item["campaign_advance_authorized"] is False
            and item["standing"] == "INFORMATION_ONLY"
            and item["authority_effect"] == "NONE" and item["real_a5"] is False
            and item["g0"] == "CLOSED", "QUALIFICATION_VALIDATOR_VERDICT_REFUSED")
    return {**deepcopy(item), "verdict_root": envelope["verdict_root"],
            "signed_verdict": deepcopy(signed)}


def build_qualification_case_result(*, contract: dict[str, Any],
                                    validator_verdict: dict[str, Any]) -> dict[str, Any]:
    run = validate_qualification_run_contract(contract)
    verdict = _validate_verdict(run, validator_verdict)
    body = {
        "schema": "mosaic.ucm.qualification-case-result.v0.1",
        "run_contract_root": run["run_contract_root"], "run_id": run["run_id"],
        "case_id": verdict["case_id"], "validator_verdict": deepcopy(validator_verdict),
        "validator_verdict_root": verdict["verdict_root"],
        "outcome": verdict["outcome"],
        "observed_fixture_root": verdict["observed_fixture_root"],
        "measurement_roots": deepcopy(verdict["measurement_roots"]),
        "raw_custody_roots": deepcopy(verdict["raw_custody_roots"]),
        "operation_instance_roots": deepcopy(verdict["operation_instance_roots"]),
        "restoration_outcome": verdict["restoration_outcome"],
        "automatic_retry_count": 0,
        "truth_basis": "PINNED_VALIDATOR_VERDICT_OVER_EXACT_RAW_CUSTODY",
        "acceptance_granted": False, "campaign_advance_authorized": False,
        **BOUNDARY,
    }
    return _rooted(body, "case_result_root")


def validate_qualification_case_result(contract: Any, value: Any) -> dict[str, Any]:
    run = validate_qualification_run_contract(contract)
    fields = {
        "schema", "run_contract_root", "run_id", "case_id", "validator_verdict",
        "validator_verdict_root", "outcome", "observed_fixture_root",
        "measurement_roots", "raw_custody_roots", "operation_instance_roots",
        "restoration_outcome", "automatic_retry_count", "truth_basis",
        "acceptance_granted", "campaign_advance_authorized", "standing",
        "authority_effect", "real_a5", "g0",
    }
    item = _validate_rooted(value, schema="mosaic.ucm.qualification-case-result.v0.1",
                            root_field="case_result_root", fields=fields,
                            code="QUALIFICATION_CASE_RESULT_REFUSED")
    rebuilt = build_qualification_case_result(contract=run,
                                              validator_verdict=item["validator_verdict"])
    require(rebuilt == item, "QUALIFICATION_CASE_RESULT_REFUSED")
    return item


def evaluate_qualification_run(*, contract: dict[str, Any],
                               results: list[dict[str, Any]]) -> dict[str, Any]:
    run = validate_qualification_run_contract(contract)
    require(type(results) is list, "QUALIFICATION_RESULTS_REFUSED")
    supplied: dict[str, dict[str, Any]] = {}
    for raw in results:
        result = validate_qualification_case_result(run, raw)
        require(result["case_id"] not in supplied,
                "QUALIFICATION_CASE_RESULT_DUPLICATE_REFUSED")
        supplied[result["case_id"]] = result
    required = run["case_ids"]
    require(set(supplied) <= set(required), "QUALIFICATION_CASE_RESULT_UNEXPECTED_REFUSED")
    missing = [case_id for case_id in required if case_id not in supplied]
    outcomes = {case_id: supplied[case_id]["outcome"] for case_id in supplied}
    unknown = sorted(case_id for case_id, outcome in outcomes.items() if outcome == "UNKNOWN")
    failed = sorted(case_id for case_id, outcome in outcomes.items() if outcome == "FAIL")
    skipped = sorted(case_id for case_id, outcome in outcomes.items() if outcome == "SKIPPED")
    by_id = {row["case_id"]: row for row in run["cases"]}
    unknown_mutations = sorted(case_id for case_id in unknown
                               if by_id[case_id]["operation_class"] == "MUTATION")
    unknown_observations = sorted(case_id for case_id in unknown
                                  if by_id[case_id]["operation_class"] == "OBSERVATION")
    unknown_pure = sorted(set(unknown) - set(unknown_mutations) - set(unknown_observations))
    if unknown_mutations:
        status, resume = "HOLD_UNKNOWN_MUTATION_RECONCILIATION_REQUIRED", "RECONCILE_WITHOUT_REDISPATCH"
    elif unknown_observations:
        status, resume = "HOLD_FRESH_OBSERVATION_REQUIRED", "OBSERVE_FRESH_WITHIN_BUDGET"
    elif unknown_pure:
        status, resume = "HOLD_PURE_RECOMPUTE_AVAILABLE", "RECOMPUTE_PURE_CASE"
    elif failed:
        status, resume = "FAIL_QUALIFICATION", "STOP_FAILED"
    elif skipped:
        status, resume = "HOLD_SKIPPED_CASE_REQUIRES_REPLAN", "REPLAN_SKIPPED_CASES"
    elif missing:
        status, resume = "HOLD_COVERAGE_INCOMPLETE", "EXECUTE_READY_CASES"
    else:
        status, resume = "PASS_LOCAL_SINGLE_HOST", "SEAL_RESULT"
    passed_cases = {case_id for case_id, outcome in outcomes.items() if outcome == "PASS"}
    ready = [case_id for case_id in missing
             if set(by_id[case_id]["depends_on_case_ids"]) <= passed_cases]
    if resume == "EXECUTE_READY_CASES" and not ready:
        status, resume = "HOLD_DEPENDENCY_BLOCKED", "RESOLVE_PREDECESSOR_CASES"
    body = {
        "schema": "mosaic.ucm.qualification-run-evaluation.v0.1",
        "run_contract_root": run["run_contract_root"], "run_id": run["run_id"],
        "acceptance_case_id": run["acceptance_case_id"],
        "acceptance_case_root": run["acceptance_case_root"],
        "direct_closure_check_id": run["direct_closure_check_id"],
        "execution_graph_root": run["execution_graph_root"],
        "required_case_ids": required,
        "case_result_roots": [supplied[case_id]["case_result_root"] for case_id in required
                              if case_id in supplied],
        "missing_case_ids": missing, "unknown_case_ids": unknown,
        "unknown_mutation_case_ids": unknown_mutations,
        "failed_case_ids": failed, "skipped_case_ids": skipped,
        "next_ready_case_ids": ready, "status": status, "resume_action": resume,
        "coverage_complete": not missing and not skipped,
        "acceptance_case_locally_closed": status == "PASS_LOCAL_SINGLE_HOST",
        "effect_redispatch_allowed": False, "result_seal_required": True,
        "campaign_advance_authorized": False, "producer_acceptance_granted": False,
        "release_qualified": False, **BOUNDARY,
    }
    return _rooted(body, "evaluation_root")


def build_qualification_result_seal(*, contract: dict[str, Any],
                                    results: list[dict[str, Any]],
                                    evaluation: dict[str, Any],
                                    lease: dict[str, Any],
                                    source_manifest_root: str,
                                    environment_root: str,
                                    custody_index_root: str,
                                    seal_observed_at_ns: int,
                                    time_evidence_root: str) -> dict[str, Any]:
    run = validate_qualification_run_contract(contract)
    held = validate_qualification_run_lease(run, lease)
    recomputed = evaluate_qualification_run(contract=run, results=results)
    require(evaluation == recomputed and recomputed["status"] == "PASS_LOCAL_SINGLE_HOST"
            and recomputed["coverage_complete"] is True,
            "QUALIFICATION_RESULT_NOT_SEALABLE")
    for value in (source_manifest_root, environment_root, custody_index_root, time_evidence_root):
        _sha(value, "QUALIFICATION_RESULT_SEAL_ROOT_REFUSED")
    require(type(seal_observed_at_ns) is int
            and held["acquired_at_ns"] <= seal_observed_at_ns
            <= held["not_after_ns"], "QUALIFICATION_LEASE_FRESHNESS_REFUSED")
    body = {
        "schema": "mosaic.ucm.qualification-result-seal.v0.1",
        "run_contract_root": run["run_contract_root"], "run_id": run["run_id"],
        "evaluation_root": recomputed["evaluation_root"],
        "case_result_roots": recomputed["case_result_roots"],
        "case_denominator": run["case_denominator"], "coverage_complete": True,
        "run_lease_root": held["run_lease_root"],
        "lease_acquisition_receipt_root": held["acquisition_receipt"]["receipt_root"],
        "source_manifest_root": source_manifest_root, "environment_root": environment_root,
        "custody_index_root": custody_index_root,
        "seal_observed_at_ns": seal_observed_at_ns, "time_evidence_root": time_evidence_root,
        "status": "SEALED_PASS_LOCAL_SINGLE_HOST",
        "truth_basis": "EXACT_DENOMINATOR_PINNED_VALIDATOR_VERDICTS_WHOLE_RUN_LEASE",
        "effect_redispatch_allowed": False, "campaign_advance_eligible": True,
        "campaign_advance_authorized": False, "producer_acceptance_granted": False,
        "release_qualified": False, **BOUNDARY,
    }
    return _rooted(body, "result_seal_root")


def _validate_lease_terminal(contract: dict[str, Any], lease: dict[str, Any],
                             seal: dict[str, Any], value: Any) -> dict[str, Any]:
    envelope = _validate_rooted(
        value, schema="mosaic.ucm.qualification-lease-terminal.v0.1",
        root_field="receipt_root", fields={"schema", "signed_receipt"},
        code="QUALIFICATION_LEASE_TERMINAL_REFUSED")
    authority = contract["lease_authority"]
    signed = envelope["signed_receipt"]
    verified_body = verify_asymmetric(
        signed, LEASE_TERMINAL_DOMAIN,
        expected_key_root=authority["key_root"],
        public_key_hex=authority["public_key_hex"])
    fields = {
        "schema", "run_contract_root", "run_id", "run_lease_root", "result_seal_root",
        "lease_id", "holder_identity_root", "final_fixture_root", "restoration_status",
        "resource_release_receipt_roots", "released_at_ns", "status", "standing",
        "authority_effect", "real_a5", "g0",
    }
    item = exact_keys(verified_body, fields)
    require(item["schema"] == "mosaic.ucm.qualification-lease-terminal-body.v0.1",
            "QUALIFICATION_LEASE_TERMINAL_REFUSED")
    require(item["run_contract_root"] == contract["run_contract_root"]
            and item["run_id"] == contract["run_id"]
            and item["run_lease_root"] == lease["run_lease_root"]
            and item["result_seal_root"] == seal["result_seal_root"]
            and item["lease_id"] == lease["lease_id"]
            and item["holder_identity_root"] == lease["holder_identity_root"]
            and item["status"] in LEASE_TERMINAL_STATUSES
            and item["restoration_status"] in {"PASS", "FAIL", "UNKNOWN"}
            and item["standing"] == "INFORMATION_ONLY"
            and item["authority_effect"] == "NONE"
            and item["real_a5"] is False and item["g0"] == "CLOSED",
            "QUALIFICATION_LEASE_TERMINAL_REFUSED")
    _sha(item["final_fixture_root"], "QUALIFICATION_LEASE_TERMINAL_REFUSED")
    release_roots = item["resource_release_receipt_roots"]
    require(type(release_roots) is dict and set(release_roots) == set(contract["resource_keys"]),
            "QUALIFICATION_LEASE_TERMINAL_REFUSED")
    for value in release_roots.values():
        _sha(value, "QUALIFICATION_LEASE_TERMINAL_REFUSED")
    require(type(item["released_at_ns"]) is int
            and item["released_at_ns"] >= seal["seal_observed_at_ns"],
            "QUALIFICATION_LEASE_TERMINAL_REFUSED")
    return {**deepcopy(item), "receipt_root": envelope["receipt_root"],
            "signed_receipt": deepcopy(signed)}


def prepare_qualification_campaign_advance(*, contract: dict[str, Any],
                                           results: list[dict[str, Any]],
                                           evaluation: dict[str, Any],
                                           lease: dict[str, Any], seal: dict[str, Any],
                                           lease_terminal_receipt: dict[str, Any],
                                           predecessor_checkpoint_root: str,
                                           predecessor_ledger_root: str,
                                           pippi_terminal_root: str,
                                           proposed_checkpoint_path: str,
                                           proposed_ledger_path: str) -> dict[str, Any]:
    run = validate_qualification_run_contract(contract)
    held = validate_qualification_run_lease(run, lease)
    expected_seal = build_qualification_result_seal(
        contract=run, results=results, evaluation=evaluation, lease=held,
        source_manifest_root=seal.get("source_manifest_root"),
        environment_root=seal.get("environment_root"),
        custody_index_root=seal.get("custody_index_root"),
        seal_observed_at_ns=seal.get("seal_observed_at_ns"),
        time_evidence_root=seal.get("time_evidence_root"))
    require(seal == expected_seal, "QUALIFICATION_RESULT_SEAL_REFUSED")
    terminal = _validate_lease_terminal(run, held, expected_seal, lease_terminal_receipt)
    require(terminal["status"] == "RELEASED" and terminal["restoration_status"] == "PASS"
            and terminal["final_fixture_root"] == run["fixture_root"],
            "QUALIFICATION_LEASE_NOT_CLOSED")
    for value in (predecessor_checkpoint_root, predecessor_ledger_root, pippi_terminal_root):
        _sha(value, "QUALIFICATION_ADVANCE_ROOT_REFUSED")
    paths = [_relative_path(proposed_checkpoint_path, "QUALIFICATION_ADVANCE_PATH_REFUSED"),
             _relative_path(proposed_ledger_path, "QUALIFICATION_ADVANCE_PATH_REFUSED")]
    require(len(set(paths)) == 2, "QUALIFICATION_ADVANCE_PATH_REFUSED")
    paths = sorted(paths)
    body = {
        "schema": "mosaic.ucm.qualification-campaign-advance-proposal.v0.1",
        "result_seal_root": expected_seal["result_seal_root"],
        "run_contract_root": run["run_contract_root"],
        "lease_terminal_receipt_root": terminal["receipt_root"],
        "predecessor_checkpoint_root": predecessor_checkpoint_root,
        "predecessor_ledger_root": predecessor_ledger_root,
        "pippi_terminal_root": pippi_terminal_root,
        "proposed_write_paths": paths,
        "commit_protocol": "COMPARE_PREDECESSORS_THEN_ATOMIC_TWO_ARTIFACT_COMMIT",
        "recovery_protocol": "RECONCILE_PREPARED_OR_PARTIAL_COMMIT_WITHOUT_REEXECUTING_QUALIFICATION",
        "status": "PREPARED_NOT_AUTHORIZED", "automatic_retries": 0,
        "qualification_reexecution_allowed": False, "commit_authorized": False,
        "campaign_advance_authorized": False, **BOUNDARY,
    }
    return _rooted(body, "advance_proposal_root")
