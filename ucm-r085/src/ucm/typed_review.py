"""S/CM1/CM2/IC-typed review programs and bounded saturation.

The program separates lane design from observations and findings.  A passing
check must resolve the exact predicate for its obligation; proxy checks cannot
close unrelated criteria.  Saturation is a scoped stopping decision, never a
claim that no defect exists.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from uclop.canonical import exact_keys, require, require_root, root

from .pippi_global import BOUNDARY
from .pippi_tool_context import build_tool_response_context
from .review_evidence import (INDEPENDENCE, rederive_review_evidence_catalog,
                              resolve_review_check)


CONTRACT_SCHEMA = "mosaic.ucm.pippi-typed-review-contract.v0.2"
PLAN_SCHEMA = "mosaic.ucm.pippi-typed-review-plan.v0.2"
FINDING_SCHEMA = "mosaic.ucm.pippi-typed-review-finding.v0.1"
EVALUATION_SCHEMA = "mosaic.ucm.pippi-typed-review-evaluation.v0.2"

LANE_IDS = {
    "HAPPY_PATH", "SEMANTIC_CORRECTNESS", "ARCHITECTURE_CONFORMANCE",
    "EVIDENCE_CUSTODY", "FAIL_CLOSED_HARDENING", "RECOVERY_UNCERTAINTY",
    "PORTABILITY_DETERMINISM", "PERFORMANCE_RESOURCE", "HUMAN_PROJECTION",
    "INTEGRATION_INTEROP", "PACKAGING_RELEASE",
}
METHODS = {"INSPECT", "TEST", "REPLAY", "RECOMPUTE", "ANALYZE", "OBSERVE"}
DEPTHS = {"BASIC", "FOCUSED", "COMPREHENSIVE"}
COVERAGES = {"SAMPLED", "REPRESENTATIVE", "EXHAUSTIVE_DECLARED_DENOMINATOR"}
SEVERITIES = {"INFO", "LOW", "MED", "HIGH", "CRITICAL"}


def _identifier(value: Any, code: str) -> str:
    require(type(value) is str and bool(value) and value == value.strip()
            and len(value) <= 192
            and all(ch.isalnum() or ch in "._:-/@+" for ch in value), code)
    return value


def _text(value: Any, code: str, maximum: int = 16384) -> str:
    require(type(value) is str and bool(value.strip()) and len(value.encode("utf-8")) <= maximum, code)
    return value


def _ids(value: Any, code: str, *, allow_empty: bool = True) -> list[str]:
    require(type(value) is list and (allow_empty or bool(value)), code)
    result = [_identifier(row, code) for row in value]
    require(result == sorted(set(result)), code)
    return result


def _roots(value: Any, code: str, *, allow_empty: bool = True) -> list[str]:
    require(type(value) is list and (allow_empty or bool(value)), code)
    result = [require_root(row) for row in value]
    require(result == sorted(set(result)), code)
    return result


def typed_review_contract() -> dict[str, Any]:
    body = {
        "schema": CONTRACT_SCHEMA,
        "specification": {"lane_vocabulary": sorted(LANE_IDS), "methods": sorted(METHODS),
                          "depths": sorted(DEPTHS), "coverages": sorted(COVERAGES)},
        "cm1": {
            "exact_subject_binding": True,
            "criterion_specific_predicate_and_check": True,
            "check_and_evidence_referents_resolve": True,
            "independence_requirement_is_enforced": True,
            "evidence_required_for_pass": True,
            "counterevidence_and_unknowns_preserved": True,
            "uncovered_obligation_fails_closed": True,
            "saturation_is_not_bug_absence": True,
            "review_grants_authority": False,
        },
        "cm2": {"lane_order_is_configurable": True, "extra_passes_are_bounded": True,
                "preference_never_overrides_cm1": True},
        "instance_configuration": {"subject_scope_roles_tools_environments_and_budget_are_bound": True},
        **BOUNDARY,
    }
    return {**body, "contract_root": root(body)}


def _normalize_obligation(raw: Any) -> dict[str, Any]:
    item = exact_keys(raw, {"obligation_id", "criterion_id", "predicate_id", "direct_check_ids",
                            "minimum_independence", "required_method", "required_depth",
                            "required_coverage", "expected_status"})
    require(item["required_method"] in METHODS and item["required_depth"] in DEPTHS
            and item["required_coverage"] in COVERAGES and item["expected_status"] == "PASS"
            and item["minimum_independence"] in INDEPENDENCE,
            "TYPED_REVIEW_OBLIGATION_INVALID")
    return {**item,
            "obligation_id": _identifier(item["obligation_id"], "TYPED_REVIEW_OBLIGATION_ID_INVALID"),
            "criterion_id": _identifier(item["criterion_id"], "TYPED_REVIEW_CRITERION_INVALID"),
            "predicate_id": _identifier(item["predicate_id"], "TYPED_REVIEW_PREDICATE_INVALID"),
            "direct_check_ids": _ids(item["direct_check_ids"], "TYPED_REVIEW_DIRECT_CHECKS_INVALID",
                                      allow_empty=False)}


def build_typed_review_plan(*, review_id: str, specification: dict[str, Any], cm1: dict[str, Any],
                            cm2: dict[str, Any], instance_configuration: dict[str, Any],
                            predecessor_review_root: str | None,
                            lanes: list[dict[str, Any]]) -> dict[str, Any]:
    spec = exact_keys(specification, {"objective", "subject_class"})
    hard = exact_keys(cm1, {"required_lane_ids", "required_obligation_ids",
                            "closure_requires_direct_predicate", "counterevidence_preserved",
                            "unknown_fails_closed"})
    preference = exact_keys(cm2, {"lane_order", "quiet_pass_window", "severity_order"})
    instance = exact_keys(instance_configuration, {
        "subject_root", "artifact_roots", "scope_roots", "reviewer_role_roots",
        "environment_roots", "tool_roots", "budget",
    })
    require(all(hard[key] is True for key in ("closure_requires_direct_predicate",
            "counterevidence_preserved", "unknown_fails_closed")), "TYPED_REVIEW_CM1_WEAKENING_REFUSED")
    required_lanes = _ids(hard["required_lane_ids"], "TYPED_REVIEW_REQUIRED_LANES_INVALID", allow_empty=False)
    required_obligations = _ids(hard["required_obligation_ids"], "TYPED_REVIEW_REQUIRED_OBLIGATIONS_INVALID", allow_empty=False)
    order = preference["lane_order"]
    require(type(order) is list and len(order) == len(set(order))
            and all(row in LANE_IDS for row in order), "TYPED_REVIEW_CM2_INVALID")
    require(type(preference["quiet_pass_window"]) is int and 1 <= preference["quiet_pass_window"] <= 20,
            "TYPED_REVIEW_CM2_INVALID")
    require(preference["severity_order"] == ["CRITICAL", "HIGH", "MED", "LOW", "INFO"],
            "TYPED_REVIEW_CM2_INVALID")
    for key in ("subject_root",): require_root(instance[key])
    budget = exact_keys(instance["budget"], {"maximum_passes", "maximum_observations"})
    require(all(type(row) is int and row > 0 for row in budget.values()), "TYPED_REVIEW_BUDGET_INVALID")
    normalized_lanes, seen_lanes, seen_obligations = [], set(), set()
    for raw in lanes:
        lane = exact_keys(raw, {"lane_id", "applicability", "objective", "obligations"})
        lane_id = lane["lane_id"]
        require(lane_id in LANE_IDS and lane_id not in seen_lanes, "TYPED_REVIEW_LANE_INVALID")
        seen_lanes.add(lane_id)
        require(lane["applicability"] in {"APPLICABLE", "NOT_APPLICABLE"}, "TYPED_REVIEW_APPLICABILITY_INVALID")
        obligations = sorted((_normalize_obligation(row) for row in lane["obligations"]), key=lambda row: row["obligation_id"])
        require((lane["applicability"] == "APPLICABLE" and bool(obligations))
                or (lane["applicability"] == "NOT_APPLICABLE" and not obligations),
                "TYPED_REVIEW_LANE_OBLIGATIONS_INVALID")
        for obligation in obligations:
            require(obligation["obligation_id"] not in seen_obligations, "TYPED_REVIEW_OBLIGATION_DUPLICATE")
            seen_obligations.add(obligation["obligation_id"])
        normalized_lanes.append({"lane_id": lane_id, "applicability": lane["applicability"],
                                 "objective": _text(lane["objective"], "TYPED_REVIEW_LANE_OBJECTIVE_INVALID"),
                                 "obligations": obligations})
    normalized_lanes.sort(key=lambda row: row["lane_id"])
    require(set(required_lanes).issubset(seen_lanes), "TYPED_REVIEW_REQUIRED_LANE_MISSING")
    require(set(required_obligations).issubset(seen_obligations), "TYPED_REVIEW_REQUIRED_OBLIGATION_MISSING")
    require(set(order) == seen_lanes, "TYPED_REVIEW_LANE_ORDER_DENOMINATOR_MISMATCH")
    predecessor = None if predecessor_review_root is None else require_root(predecessor_review_root)
    body = {
        "schema": PLAN_SCHEMA,
        "review_id": _identifier(review_id, "TYPED_REVIEW_ID_INVALID"),
        "contract_root": typed_review_contract()["contract_root"],
        "specification": {"objective": _text(spec["objective"], "TYPED_REVIEW_OBJECTIVE_INVALID"),
                          "subject_class": _identifier(spec["subject_class"], "TYPED_REVIEW_SUBJECT_CLASS_INVALID")},
        "cm1": {**hard, "required_lane_ids": required_lanes,
                "required_obligation_ids": required_obligations},
        "cm2": deepcopy(preference),
        "instance_configuration": {
            "subject_root": instance["subject_root"],
            "artifact_roots": _roots(instance["artifact_roots"], "TYPED_REVIEW_ARTIFACT_ROOTS_INVALID", allow_empty=False),
            "scope_roots": _roots(instance["scope_roots"], "TYPED_REVIEW_SCOPE_ROOTS_INVALID", allow_empty=False),
            "reviewer_role_roots": _roots(instance["reviewer_role_roots"], "TYPED_REVIEW_REVIEWER_ROLES_INVALID", allow_empty=False),
            "environment_roots": _roots(instance["environment_roots"], "TYPED_REVIEW_ENVIRONMENTS_INVALID", allow_empty=False),
            "tool_roots": _roots(instance["tool_roots"], "TYPED_REVIEW_TOOLS_INVALID", allow_empty=False),
            "budget": deepcopy(budget),
        },
        "predecessor_review_root": predecessor,
        "lanes": normalized_lanes,
        "review_grants_authority": False,
        **BOUNDARY,
    }
    return {**body, "review_plan_root": root(body)}


def validate_typed_review_plan(value: Any) -> dict[str, Any]:
    item = exact_keys(value, {"schema", "review_id", "contract_root", "specification", "cm1", "cm2",
                              "instance_configuration", "predecessor_review_root", "lanes",
                              "review_grants_authority", "standing", "authority_effect", "real_a5", "g0",
                              "review_plan_root"})
    require(item["schema"] == PLAN_SCHEMA and item["contract_root"] == typed_review_contract()["contract_root"]
            and item["review_grants_authority"] is False
            and all(item[key] == value for key, value in BOUNDARY.items()), "TYPED_REVIEW_PLAN_INVALID")
    rebuilt = build_typed_review_plan(**{key: item[key] for key in (
        "review_id", "specification", "cm1", "cm2", "instance_configuration",
        "predecessor_review_root", "lanes")})
    require(item == rebuilt, "TYPED_REVIEW_PLAN_INVALID")
    return deepcopy(item)


def build_typed_review_finding(*, finding_id: str, plan_root: str, subject_root: str,
                               obligation_id: str, severity: str, status: str,
                               summary: str, evidence_roots: list[str], counterevidence_roots: list[str]) -> dict[str, Any]:
    require(severity in SEVERITIES and status in {"OPEN", "CLOSED", "DEFERRED", "DUPLICATE"},
            "TYPED_REVIEW_FINDING_CLASS_INVALID")
    body = {
        "schema": FINDING_SCHEMA,
        "finding_id": _identifier(finding_id, "TYPED_REVIEW_FINDING_ID_INVALID"),
        "plan_root": require_root(plan_root),
        "subject_root": require_root(subject_root),
        "obligation_id": _identifier(obligation_id, "TYPED_REVIEW_FINDING_OBLIGATION_INVALID"),
        "severity": severity,
        "status": status,
        "summary": _text(summary, "TYPED_REVIEW_FINDING_SUMMARY_INVALID"),
        "evidence_roots": _roots(evidence_roots, "TYPED_REVIEW_FINDING_EVIDENCE_INVALID", allow_empty=False),
        "counterevidence_roots": _roots(counterevidence_roots, "TYPED_REVIEW_FINDING_COUNTEREVIDENCE_INVALID"),
        **BOUNDARY,
    }
    return {**body, "finding_root": root(body)}


def validate_typed_review_finding(value: Any) -> dict[str, Any]:
    item = exact_keys(value, {"schema", "finding_id", "plan_root", "subject_root", "obligation_id",
                              "severity", "status", "summary", "evidence_roots", "counterevidence_roots",
                              "standing", "authority_effect", "real_a5", "g0", "finding_root"})
    require(item["schema"] == FINDING_SCHEMA and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "TYPED_REVIEW_FINDING_INVALID")
    rebuilt = build_typed_review_finding(**{key: item[key] for key in (
        "finding_id", "plan_root", "subject_root", "obligation_id", "severity", "status",
        "summary", "evidence_roots", "counterevidence_roots")})
    require(item == rebuilt, "TYPED_REVIEW_FINDING_INVALID")
    return deepcopy(item)


def _normalize_pass(raw: Any, plan: dict[str, Any]) -> dict[str, Any]:
    item = exact_keys(raw, {"pass_id", "plan_root", "subject_root", "reviewer_root", "independence",
                            "new_actionable_finding_count", "observations"})
    require(item["plan_root"] == plan["review_plan_root"]
            and item["subject_root"] == plan["instance_configuration"]["subject_root"],
            "TYPED_REVIEW_PASS_BINDING_MISMATCH")
    require(item["independence"] in {"BUILDER", "OPERATOR", "INDEPENDENT"}, "TYPED_REVIEW_INDEPENDENCE_INVALID")
    require(type(item["new_actionable_finding_count"]) is int and item["new_actionable_finding_count"] >= 0,
            "TYPED_REVIEW_PASS_COUNT_INVALID")
    observations = []
    seen = set()
    for raw_observation in item["observations"]:
        observation = exact_keys(raw_observation, {"obligation_id", "predicate_id", "check_id", "status",
                                                    "evidence_roots", "counterevidence_roots", "notes"})
        obligation_id = _identifier(observation["obligation_id"], "TYPED_REVIEW_OBSERVATION_INVALID")
        require(obligation_id not in seen, "TYPED_REVIEW_OBSERVATION_DUPLICATE"); seen.add(obligation_id)
        require(observation["status"] in {"PASS", "FAIL", "UNKNOWN", "NOT_APPLICABLE"},
                "TYPED_REVIEW_OBSERVATION_STATUS_INVALID")
        evidence = _roots(observation["evidence_roots"], "TYPED_REVIEW_OBSERVATION_EVIDENCE_INVALID")
        if observation["status"] == "PASS":
            require(bool(evidence), "TYPED_REVIEW_PASS_EVIDENCE_REQUIRED")
        observations.append({
            "obligation_id": obligation_id,
            "predicate_id": _identifier(observation["predicate_id"], "TYPED_REVIEW_OBSERVATION_PREDICATE_INVALID"),
            "check_id": _identifier(observation["check_id"], "TYPED_REVIEW_OBSERVATION_CHECK_INVALID"),
            "status": observation["status"],
            "evidence_roots": evidence,
            "counterevidence_roots": _roots(observation["counterevidence_roots"], "TYPED_REVIEW_OBSERVATION_COUNTEREVIDENCE_INVALID"),
            "notes": _text(observation["notes"], "TYPED_REVIEW_OBSERVATION_NOTES_INVALID"),
        })
    observations.sort(key=lambda row: row["obligation_id"])
    return {"pass_id": _identifier(item["pass_id"], "TYPED_REVIEW_PASS_ID_INVALID"),
            "plan_root": item["plan_root"], "subject_root": item["subject_root"],
            "reviewer_root": require_root(item["reviewer_root"]), "independence": item["independence"],
            "new_actionable_finding_count": item["new_actionable_finding_count"], "observations": observations}


def evaluate_typed_review(*, plan: dict[str, Any], expected_plan_root: str,
                          passes: list[dict[str, Any]],
                          findings: list[dict[str, Any]],
                          evidence_catalog: dict[str, Any],
                          evidence_sources: list[dict[str, Any]],
                          expected_evidence_catalog_root: str) -> dict[str, Any]:
    review = validate_typed_review_plan(plan)
    require(review["review_plan_root"] == require_root(expected_plan_root),
            "TYPED_REVIEW_EXPECTED_PLAN_ROOT_MISMATCH")
    require(type(passes) is list and bool(passes), "TYPED_REVIEW_PASSES_REQUIRED")
    derived_catalog = rederive_review_evidence_catalog(
        catalog=evidence_catalog, sources=evidence_sources,
        expected_catalog_root=expected_evidence_catalog_root,
        expected_subject_root=review["instance_configuration"]["subject_root"])
    normalized_passes = [_normalize_pass(row, review) for row in passes]
    pass_ids = [row["pass_id"] for row in normalized_passes]
    require(len(pass_ids) == len(set(pass_ids)), "TYPED_REVIEW_PASS_DUPLICATE")
    require(len(normalized_passes) <= review["instance_configuration"]["budget"]["maximum_passes"],
            "TYPED_REVIEW_PASS_BUDGET_EXCEEDED")
    obligation_map = {obligation["obligation_id"]: (lane["lane_id"], obligation)
                      for lane in review["lanes"] for obligation in lane["obligations"]}
    required = set(review["cm1"]["required_obligation_ids"])
    observed_status: dict[str, str] = {obligation: "UNKNOWN" for obligation in required}
    observed_independence: dict[str, str] = {}
    for pass_record in normalized_passes:
        for observation in pass_record["observations"]:
            require(observation["obligation_id"] in obligation_map, "TYPED_REVIEW_OBSERVATION_OBLIGATION_UNKNOWN")
            obligation = obligation_map[observation["obligation_id"]][1]
            require(observation["predicate_id"] == obligation["predicate_id"],
                    "TYPED_REVIEW_PROXY_PREDICATE_REFUSED")
            if observation["status"] == "PASS":
                require(observation["check_id"] in obligation["direct_check_ids"],
                        "TYPED_REVIEW_DIRECT_CHECK_UNDECLARED")
                resolved = resolve_review_check(
                    catalog=derived_catalog,
                    expected_catalog_root=expected_evidence_catalog_root,
                    expected_subject_root=review["instance_configuration"]["subject_root"],
                    check_id=observation["check_id"], evidence_roots=observation["evidence_roots"],
                    minimum_independence=obligation["minimum_independence"])
                require(INDEPENDENCE[pass_record["independence"]] <= INDEPENDENCE[resolved["independence"]],
                        "TYPED_REVIEW_PASS_INDEPENDENCE_OVERCLAIM")
                observed_independence[observation["obligation_id"]] = resolved["independence"]
            previous = observed_status.get(observation["obligation_id"], "UNKNOWN")
            precedence = {"FAIL": 3, "UNKNOWN": 2, "PASS": 1, "NOT_APPLICABLE": 0}
            if precedence[observation["status"]] > precedence[previous]:
                observed_status[observation["obligation_id"]] = observation["status"]
            elif previous == "UNKNOWN" and observation["status"] == "PASS":
                observed_status[observation["obligation_id"]] = "PASS"
    normalized_findings = [validate_typed_review_finding(row) for row in findings]
    require(all(row["plan_root"] == review["review_plan_root"]
                and row["subject_root"] == review["instance_configuration"]["subject_root"]
                and row["obligation_id"] in obligation_map for row in normalized_findings),
            "TYPED_REVIEW_FINDING_BINDING_MISMATCH")
    open_findings = [row for row in normalized_findings if row["status"] == "OPEN"]
    lane_results = []
    for lane in review["lanes"]:
        if lane["applicability"] == "NOT_APPLICABLE":
            status = "NOT_APPLICABLE"
        else:
            statuses = [observed_status.get(row["obligation_id"], "UNKNOWN") for row in lane["obligations"]]
            status = "FAIL" if "FAIL" in statuses else ("UNKNOWN" if "UNKNOWN" in statuses else "PASS")
        lane_results.append({"lane_id": lane["lane_id"], "status": status,
                             "obligation_count": len(lane["obligations"])})
    all_required_pass = all(observed_status.get(row) == "PASS" for row in required)
    window = review["cm2"]["quiet_pass_window"]
    quiet = len(normalized_passes) >= window and all(
        row["new_actionable_finding_count"] == 0
        and required.issubset({observation["obligation_id"] for observation in row["observations"]
                               if observation["status"] == "PASS"})
        for row in normalized_passes[-window:])
    if not all_required_pass:
        saturation, reason = "CONTINUE", "REQUIRED_OBLIGATION_NOT_PROVEN"
    elif open_findings:
        saturation, reason = "CONTINUE", "OPEN_FINDINGS_REMAIN"
    elif not quiet:
        saturation, reason = "CONTINUE", "QUIET_PASS_WINDOW_NOT_MET"
    else:
        assurance = min((INDEPENDENCE[value] for value in observed_independence.values()), default=0)
        if assurance >= INDEPENDENCE["INDEPENDENT"]:
            saturation = "INDEPENDENT_SATURATED_FOR_DECLARED_SCOPE"
        elif assurance >= INDEPENDENCE["OPERATOR"]:
            saturation = "OPERATOR_SATURATED_FOR_DECLARED_SCOPE"
        else:
            saturation = "CONSTRUCTION_SATURATED_FOR_DECLARED_SCOPE"
        reason = "DECLARED_STOPPING_POLICY_MET"
    incomplete = [row for row in sorted(required) if observed_status.get(row) != "PASS"]
    agent_context = build_tool_response_context(
        surface="EVALUATE_TYPED_REVIEW",
        rule_ids=["TOOL_RESPONSE_CONTEXT_DISCIPLINE", "TYPED_REVIEW_DISCIPLINE", "UGK_CLAIM_DISCIPLINE"],
        reason_codes=[reason, "REVIEW_RESULT_CONTEXT_REQUIRED"],
        variables={"review_plan_root": review["review_plan_root"],
                   "subject_root": review["instance_configuration"]["subject_root"],
                   "saturation_status": saturation, "open_finding_count": len(open_findings),
                   "incomplete_obligation_ids": incomplete},
        context_lines=[
            "Do not call the review complete while an obligation is FAIL or UNKNOWN or an open finding remains.",
            "A check may support only the exact predicate named by its obligation; proxy evidence does not close it.",
            "Saturation applies only to this declared subject and scope and grants no authority.",
        ], source_roots=sorted({review["contract_root"], review["review_plan_root"]}))
    body = {
        "schema": EVALUATION_SCHEMA,
        "review_plan_root": review["review_plan_root"],
        "subject_root": review["instance_configuration"]["subject_root"],
        "evidence_catalog_root": require_root(expected_evidence_catalog_root),
        "pass_roots": [root(row) for row in normalized_passes],
        "finding_roots": sorted(row["finding_root"] for row in normalized_findings),
        "lane_results": lane_results,
        "required_obligation_results": [{"obligation_id": row, "status": observed_status.get(row, "UNKNOWN")}
                                        for row in sorted(required)],
        "open_finding_count": len(open_findings),
        "saturation_status": saturation,
        "assurance_level": ("INDEPENDENT" if saturation.startswith("INDEPENDENT_") else
                            "OPERATOR" if saturation.startswith("OPERATOR_") else
                            "BUILDER" if saturation.startswith("CONSTRUCTION_") else "INCOMPLETE"),
        "reason_code": reason,
        "saturation_nonclaims": ["NO_CLAIM_OF_BUG_ABSENCE", "NO_AUTHORITY_OR_PUBLICATION_PERMISSION",
                                  "ONLY_THE_DECLARED_SUBJECT_SCOPE_LANES_AND_PASSES_ARE_COVERED"],
        "review_grants_authority": False,
        "agent_context": agent_context,
        **BOUNDARY,
    }
    return {**body, "evaluation_root": root(body)}
