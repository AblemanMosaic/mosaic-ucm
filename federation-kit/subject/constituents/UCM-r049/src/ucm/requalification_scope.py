"""Pure evidence-scope and requalification records.

This module joins the existing Dependency and Evidence Graph to qualification
lanes without introducing another runner or cache.  It answers which claims
are affected by a component change and what kind of fresh work is required.
It never executes a check, replays an effect, qualifies a release, or grants
publication/deployment authority.
"""
from __future__ import annotations

from copy import deepcopy
import re
from typing import Any

from uclop.canonical import exact_keys, require, root

from .system import BOUNDARY


HEX64 = re.compile(r"[0-9a-f]{64}\Z")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]*\Z")

COMPONENT_ROLES = (
    "RUNTIME_EFFECTS",
    "PROTOCOLS_SCHEMAS",
    "ADAPTERS",
    "TESTS",
    "VALIDATORS",
    "PACKAGING_CI_DOCS",
    "EXTERNAL_DEPENDENCIES",
)
CLOSURE_COVERAGE = ("COMPLETE", "INCOMPLETE")
CLAIM_CLASSES = (
    "RUNTIME_BEHAVIOR",
    "EFFECT_SAFETY",
    "PROTOCOL_CONFORMANCE",
    "ADAPTER_CONFORMANCE",
    "TEST_CONFORMANCE",
    "VALIDATOR_CONFORMANCE",
    "PACKAGING_CUSTODY",
    "DOCUMENTATION_PROJECTION",
    "PORTABILITY",
    "RELEASE_INTEGRITY",
)
OPERATION_CLASSES = ("PURE", "OBSERVATION", "MUTATION")
DISPOSITIONS = (
    "RETAIN",
    "REVALIDATE_RAW_EVIDENCE",
    "RERUN_PURE_CHECK",
    "REFRESH_OBSERVATION",
    "EFFECTFUL_CASE_HELD_FOR_AUTHORIZED_LANE",
    "FULL_QUALIFICATION",
)
FRESHNESS_STATUSES = ("FRESH", "STALE", "UNKNOWN")


def _sha(value: Any, code: str) -> str:
    require(type(value) is str and HEX64.fullmatch(value) is not None, code)
    return value


def _identifier(value: Any, code: str) -> str:
    require(type(value) is str and 0 < len(value) <= 192
            and IDENTIFIER.fullmatch(value) is not None, code)
    return value


def _sorted_ids(values: Any, code: str, *, allow_empty: bool = False) -> list[str]:
    require(type(values) is list and (allow_empty or bool(values)), code)
    result = [_identifier(value, code) for value in values]
    require(result == sorted(set(result)), code)
    return result


def _sorted_roots(values: Any, code: str, *, allow_empty: bool = False) -> list[str]:
    require(type(values) is list and (allow_empty or bool(values)), code)
    result = [_sha(value, code) for value in values]
    require(result == sorted(set(result)), code)
    return result


def _seal(body: dict[str, Any], field: str) -> dict[str, Any]:
    return {**body, field: root(body)}


def _component(raw: Any) -> dict[str, Any]:
    item = exact_keys(raw, {
        "component_id", "role", "state_root", "semantic_root",
        "governance_root", "environment_root", "depends_on_component_ids",
        "closure_coverage",
    })
    _identifier(item["component_id"], "REQUALIFICATION_COMPONENT_ID_REFUSED")
    require(item["role"] in COMPONENT_ROLES, "REQUALIFICATION_COMPONENT_ROLE_REFUSED")
    for field in ("state_root", "semantic_root", "governance_root", "environment_root"):
        _sha(item[field], "REQUALIFICATION_COMPONENT_ROOT_REFUSED")
    dependencies = _sorted_ids(item["depends_on_component_ids"],
                               "REQUALIFICATION_COMPONENT_DEPENDENCIES_REFUSED",
                               allow_empty=True)
    require(item["closure_coverage"] in CLOSURE_COVERAGE,
            "REQUALIFICATION_COMPONENT_CLOSURE_REFUSED")
    return {**deepcopy(item), "depends_on_component_ids": dependencies}


def _assert_acyclic(components: list[dict[str, Any]]) -> None:
    by_id = {row["component_id"]: row for row in components}
    for row in components:
        require(all(dep in by_id and dep != row["component_id"]
                    for dep in row["depends_on_component_ids"]),
                "REQUALIFICATION_COMPONENT_DEPENDENCIES_REFUSED")
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(component_id: str) -> None:
        require(component_id not in visiting, "REQUALIFICATION_COMPONENT_CYCLE")
        if component_id in visited:
            return
        visiting.add(component_id)
        for dependency in by_id[component_id]["depends_on_component_ids"]:
            visit(dependency)
        visiting.remove(component_id)
        visited.add(component_id)

    for component_id in sorted(by_id):
        visit(component_id)


def build_evidence_scope_profile(*, profile_id: str, profile_version: str,
                                 subject_root: str, jurisdiction_root: str,
                                 policy_root: str,
                                 components: list[dict[str, Any]]) -> dict[str, Any]:
    """Bind separated component commitments for one exact subject."""
    _identifier(profile_id, "REQUALIFICATION_PROFILE_ID_REFUSED")
    _identifier(profile_version, "REQUALIFICATION_PROFILE_VERSION_REFUSED")
    for value in (subject_root, jurisdiction_root, policy_root):
        _sha(value, "REQUALIFICATION_PROFILE_ROOT_REFUSED")
    require(type(components) is list and bool(components),
            "REQUALIFICATION_COMPONENT_DENOMINATOR_REFUSED")
    rows = sorted((_component(row) for row in components), key=lambda row: row["component_id"])
    component_ids = [row["component_id"] for row in rows]
    require(len(component_ids) == len(set(component_ids)),
            "REQUALIFICATION_COMPONENT_DENOMINATOR_REFUSED")
    require(set(row["role"] for row in rows) == set(COMPONENT_ROLES),
            "REQUALIFICATION_COMPONENT_ROLE_DENOMINATOR_REFUSED")
    _assert_acyclic(rows)
    domain_rows = {
        "state_commitment_root": [
            {"component_id": row["component_id"], "root": row["state_root"]}
            for row in rows],
        "semantic_commitment_root": [
            {"component_id": row["component_id"], "root": row["semantic_root"]}
            for row in rows],
        "governance_commitment_root": [
            {"component_id": row["component_id"], "root": row["governance_root"]}
            for row in rows],
        "environment_commitment_root": [
            {"component_id": row["component_id"], "root": row["environment_root"]}
            for row in rows],
    }
    body = {
        "schema": "mosaic.ucm.evidence-scope-profile.v0.1",
        "profile_id": profile_id,
        "profile_version": profile_version,
        "subject_root": subject_root,
        "jurisdiction_root": jurisdiction_root,
        "policy_root": policy_root,
        "components": rows,
        "component_ids": component_ids,
        "component_denominator": len(rows),
        "required_roles": list(COMPONENT_ROLES),
        "closure_complete": all(row["closure_coverage"] == "COMPLETE" for row in rows),
        **{field: root(value) for field, value in domain_rows.items()},
        "commitment_domains_separate": True,
        "profile_is_authority": False,
        **BOUNDARY,
    }
    return _seal(body, "profile_root")


def validate_evidence_scope_profile(value: Any) -> dict[str, Any]:
    require(type(value) is dict and value.get("schema") ==
            "mosaic.ucm.evidence-scope-profile.v0.1",
            "REQUALIFICATION_PROFILE_REFUSED")
    item = deepcopy(value)
    expected = build_evidence_scope_profile(
        profile_id=item.get("profile_id"), profile_version=item.get("profile_version"),
        subject_root=item.get("subject_root"), jurisdiction_root=item.get("jurisdiction_root"),
        policy_root=item.get("policy_root"), components=item.get("components"))
    require(item == expected, "REQUALIFICATION_PROFILE_REFUSED")
    return item


def _transitive_components(component_ids: list[str],
                           components: dict[str, dict[str, Any]]) -> list[str]:
    closure = set(component_ids)
    pending = list(component_ids)
    while pending:
        current = pending.pop()
        for dependency in components[current]["depends_on_component_ids"]:
            if dependency not in closure:
                closure.add(dependency)
                pending.append(dependency)
    return sorted(closure)


def _claim(raw: Any, components: dict[str, dict[str, Any]]) -> dict[str, Any]:
    item = exact_keys(raw, {
        "claim_id", "lane_id", "case_id", "claim_class", "component_ids",
        "environment_roots", "validator_component_id", "raw_evidence_roots",
        "operation_class", "raw_evidence_revalidation_allowed",
        "freshness_required", "closure_coverage",
    })
    for field in ("claim_id", "lane_id", "case_id", "validator_component_id"):
        _identifier(item[field], "REQUALIFICATION_CLAIM_ID_REFUSED")
    require(item["claim_class"] in CLAIM_CLASSES,
            "REQUALIFICATION_CLAIM_CLASS_REFUSED")
    component_ids = _sorted_ids(item["component_ids"],
                                "REQUALIFICATION_CLAIM_COMPONENTS_REFUSED")
    require(all(component_id in components for component_id in component_ids),
            "REQUALIFICATION_CLAIM_COMPONENTS_REFUSED")
    validator_id = item["validator_component_id"]
    require(validator_id in components and components[validator_id]["role"] == "VALIDATORS"
            and validator_id in component_ids,
            "REQUALIFICATION_CLAIM_VALIDATOR_REFUSED")
    environment_roots = _sorted_roots(item["environment_roots"],
                                      "REQUALIFICATION_CLAIM_ENVIRONMENT_REFUSED",
                                      allow_empty=True)
    evidence_roots = _sorted_roots(item["raw_evidence_roots"],
                                   "REQUALIFICATION_CLAIM_EVIDENCE_REFUSED",
                                   allow_empty=True)
    require(item["operation_class"] in OPERATION_CLASSES,
            "REQUALIFICATION_CLAIM_OPERATION_REFUSED")
    require(type(item["raw_evidence_revalidation_allowed"]) is bool
            and type(item["freshness_required"]) is bool,
            "REQUALIFICATION_CLAIM_POLICY_REFUSED")
    if item["raw_evidence_revalidation_allowed"]:
        require(bool(evidence_roots), "REQUALIFICATION_CLAIM_EVIDENCE_REFUSED")
    require(item["closure_coverage"] in CLOSURE_COVERAGE,
            "REQUALIFICATION_CLAIM_CLOSURE_REFUSED")
    return {
        **deepcopy(item),
        "component_ids": component_ids,
        "dependency_closure_component_ids": _transitive_components(component_ids, components),
        "environment_roots": environment_roots,
        "raw_evidence_roots": evidence_roots,
    }


def build_claim_dependency_map(*, profile: dict[str, Any], map_id: str,
                               map_version: str,
                               claims: list[dict[str, Any]]) -> dict[str, Any]:
    """Map every claim in a qualification denominator to its complete closure."""
    scope = validate_evidence_scope_profile(profile)
    _identifier(map_id, "REQUALIFICATION_MAP_ID_REFUSED")
    _identifier(map_version, "REQUALIFICATION_MAP_VERSION_REFUSED")
    require(type(claims) is list and bool(claims),
            "REQUALIFICATION_CLAIM_DENOMINATOR_REFUSED")
    components = {row["component_id"]: row for row in scope["components"]}
    rows = sorted((_claim(row, components) for row in claims), key=lambda row: row["claim_id"])
    claim_ids = [row["claim_id"] for row in rows]
    require(len(claim_ids) == len(set(claim_ids)),
            "REQUALIFICATION_CLAIM_DENOMINATOR_REFUSED")
    covered = {component_id for row in rows
               for component_id in row["dependency_closure_component_ids"]}
    require(covered == set(scope["component_ids"]),
            "REQUALIFICATION_COMPONENT_COVERAGE_REFUSED")
    body = {
        "schema": "mosaic.ucm.claim-dependency-map.v0.1",
        "map_id": map_id,
        "map_version": map_version,
        "baseline_profile_root": scope["profile_root"],
        "baseline_subject_root": scope["subject_root"],
        "component_ids": scope["component_ids"],
        "claims": rows,
        "claim_ids": claim_ids,
        "claim_denominator": len(rows),
        "closure_complete": scope["closure_complete"] and all(
            row["closure_coverage"] == "COMPLETE" for row in rows),
        "map_is_authority": False,
        **BOUNDARY,
    }
    return _seal(body, "claim_map_root")


def validate_claim_dependency_map(profile: dict[str, Any], value: Any) -> dict[str, Any]:
    scope = validate_evidence_scope_profile(profile)
    require(type(value) is dict and value.get("schema") ==
            "mosaic.ucm.claim-dependency-map.v0.1",
            "REQUALIFICATION_CLAIM_MAP_REFUSED")
    item = deepcopy(value)
    require(item.get("baseline_profile_root") == scope["profile_root"],
            "REQUALIFICATION_CLAIM_MAP_PROFILE_MISMATCH")
    claims = []
    for row in item.get("claims", []):
        claims.append({key: deepcopy(child) for key, child in row.items()
                       if key != "dependency_closure_component_ids"})
    expected = build_claim_dependency_map(
        profile=scope, map_id=item.get("map_id"), map_version=item.get("map_version"),
        claims=claims)
    require(item == expected, "REQUALIFICATION_CLAIM_MAP_REFUSED")
    return item


def _component_changes(before: dict[str, Any], after: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    before_rows = {row["component_id"]: row for row in before["components"]}
    after_rows = {row["component_id"]: row for row in after["components"]}
    denominator_changes = sorted(set(before_rows) ^ set(after_rows))
    changes: list[dict[str, Any]] = []
    fields = {
        "state_root": "STATE",
        "semantic_root": "SEMANTIC",
        "governance_root": "GOVERNANCE",
        "environment_root": "ENVIRONMENT",
        "depends_on_component_ids": "DEPENDENCY_GRAPH",
        "closure_coverage": "CLOSURE",
        "role": "ROLE",
    }
    for component_id in sorted(set(before_rows) & set(after_rows)):
        domains = sorted(domain for field, domain in fields.items()
                         if before_rows[component_id][field] != after_rows[component_id][field])
        if domains:
            changes.append({
                "component_id": component_id,
                "before_role": before_rows[component_id]["role"],
                "after_role": after_rows[component_id]["role"],
                "changed_domains": domains,
            })
    return changes, denominator_changes


def _freshness_rows(mapping: dict[str, Any], value: Any) -> tuple[list[dict[str, Any]], dict[str, str]]:
    require(type(value) is list, "REQUALIFICATION_FRESHNESS_DENOMINATOR_REFUSED")
    required = sorted(row["claim_id"] for row in mapping["claims"]
                      if row["freshness_required"])
    rows = []
    for raw in value:
        item = exact_keys(raw, {"claim_id", "status", "evidence_root"})
        _identifier(item["claim_id"], "REQUALIFICATION_FRESHNESS_CLAIM_REFUSED")
        require(item["status"] in FRESHNESS_STATUSES,
                "REQUALIFICATION_FRESHNESS_STATUS_REFUSED")
        if item["status"] == "UNKNOWN":
            require(item["evidence_root"] is None,
                    "REQUALIFICATION_FRESHNESS_EVIDENCE_REFUSED")
        else:
            _sha(item["evidence_root"], "REQUALIFICATION_FRESHNESS_EVIDENCE_REFUSED")
        rows.append(deepcopy(item))
    rows.sort(key=lambda row: row["claim_id"])
    require([row["claim_id"] for row in rows] == required,
            "REQUALIFICATION_FRESHNESS_DENOMINATOR_REFUSED")
    return rows, {row["claim_id"]: row["status"] for row in rows}


def evaluate_requalification_impact(*, before_profile: dict[str, Any],
                                    after_profile: dict[str, Any],
                                    claim_map: dict[str, Any],
                                    current_freshness: list[dict[str, Any]],
                                    release_candidate: bool,
                                    candidate_frozen: bool,
                                    review_saturation_root: str | None) -> dict[str, Any]:
    """Classify claim work without executing checks or granting authority."""
    before = validate_evidence_scope_profile(before_profile)
    after = validate_evidence_scope_profile(after_profile)
    mapping = validate_claim_dependency_map(before, claim_map)
    freshness_rows, freshness_status = _freshness_rows(mapping, current_freshness)
    require(type(release_candidate) is bool and type(candidate_frozen) is bool,
            "REQUALIFICATION_CAMPAIGN_FLAGS_REFUSED")
    require(review_saturation_root is None or
            (type(review_saturation_root) is str and
             HEX64.fullmatch(review_saturation_root) is not None),
            "REQUALIFICATION_SATURATION_ROOT_REFUSED")
    changes, denominator_changes = _component_changes(before, after)
    changed_ids = {row["component_id"] for row in changes}
    global_reasons: list[str] = []
    if denominator_changes:
        global_reasons.append("COMPONENT_DENOMINATOR_CHANGED")
    if before["profile_id"] != after["profile_id"] or before["profile_version"] != after["profile_version"]:
        global_reasons.append("PROFILE_CONTRACT_CHANGED")
    if before["jurisdiction_root"] != after["jurisdiction_root"]:
        global_reasons.append("JURISDICTION_CHANGED")
    if before["policy_root"] != after["policy_root"]:
        global_reasons.append("POLICY_CHANGED")
    if not before["closure_complete"] or not after["closure_complete"] or not mapping["closure_complete"]:
        global_reasons.append("DEPENDENCY_CLOSURE_INCOMPLETE")
    force_full = bool(global_reasons)
    after_rows = {row["component_id"]: row for row in after["components"]}
    dispositions = []
    for claim in mapping["claims"]:
        affected = sorted(set(claim["dependency_closure_component_ids"]) & changed_ids)
        current_freshness_status = freshness_status.get(claim["claim_id"], "NOT_REQUIRED")
        freshness_requires_work = (claim["freshness_required"]
                                   and current_freshness_status != "FRESH")
        reasons: list[str] = []
        if force_full:
            disposition = "FULL_QUALIFICATION"
            reasons.extend(global_reasons)
        elif freshness_requires_work:
            reasons.append("EVIDENCE_FRESHNESS_NOT_FRESH")
            if claim["operation_class"] == "PURE":
                disposition = "RERUN_PURE_CHECK"
            elif claim["operation_class"] == "OBSERVATION":
                disposition = "REFRESH_OBSERVATION"
            else:
                disposition = "EFFECTFUL_CASE_HELD_FOR_AUTHORIZED_LANE"
                reasons.append("MUTATION_REQUIRES_FRESH_AUTHORIZED_LANE")
        elif not affected:
            disposition = "RETAIN"
            reasons.append("COMPLETE_DEPENDENCY_CLOSURE_UNCHANGED")
        else:
            affected_roles = {after_rows[component_id]["role"] for component_id in affected}
            validator_only = affected_roles == {"VALIDATORS"}
            if validator_only and claim["raw_evidence_revalidation_allowed"]:
                disposition = "REVALIDATE_RAW_EVIDENCE"
                reasons.append("VALIDATOR_CHANGED_RAW_EVIDENCE_RETAINED")
            elif claim["operation_class"] == "PURE":
                disposition = "RERUN_PURE_CHECK"
                reasons.append("PURE_CLAIM_DEPENDENCY_CHANGED")
            elif claim["operation_class"] == "OBSERVATION":
                disposition = "REFRESH_OBSERVATION"
                reasons.append("OBSERVATION_DEPENDENCY_CHANGED")
            else:
                disposition = "EFFECTFUL_CASE_HELD_FOR_AUTHORIZED_LANE"
                reasons.append("MUTATION_DEPENDENCY_CHANGED_NEW_AUTHORIZATION_REQUIRED")
        dispositions.append({
            "claim_id": claim["claim_id"],
            "lane_id": claim["lane_id"],
            "case_id": claim["case_id"],
            "claim_class": claim["claim_class"],
            "operation_class": claim["operation_class"],
            "freshness_required": claim["freshness_required"],
            "current_freshness_status": current_freshness_status,
            "affected_component_ids": affected,
            "disposition": disposition,
            "reason_codes": sorted(set(reasons)),
            "raw_evidence_roots": claim["raw_evidence_roots"]
            if disposition == "REVALIDATE_RAW_EVIDENCE" else [],
            "effect_authorized": False,
            "claim_closed": False,
        })
    counts = {disposition: sum(row["disposition"] == disposition for row in dispositions)
              for disposition in DISPOSITIONS}
    campaign_ready = (candidate_frozen and review_saturation_root is not None)
    if release_candidate and not campaign_ready:
        status = "HOLD_PRE_CAMPAIGN_SATURATION_OR_FREEZE"
    elif force_full:
        status = "FULL_QUALIFICATION_REQUIRED"
    else:
        status = "IMPACT_PLAN_READY"
    body = {
        "schema": "mosaic.ucm.requalification-impact.v0.1",
        "before_profile_root": before["profile_root"],
        "after_profile_root": after["profile_root"],
        "before_subject_root": before["subject_root"],
        "after_subject_root": after["subject_root"],
        "claim_map_root": mapping["claim_map_root"],
        "current_freshness": freshness_rows,
        "freshness_denominator": len(freshness_rows),
        "release_candidate": release_candidate,
        "candidate_frozen": candidate_frozen,
        "review_saturation_root": review_saturation_root,
        "campaign_ready": campaign_ready,
        "component_changes": changes,
        "component_denominator_changes": denominator_changes,
        "global_reason_codes": sorted(set(global_reasons)),
        "claim_dispositions": dispositions,
        "claim_denominator": mapping["claim_denominator"],
        "disposition_counts": counts,
        "status": status,
        "full_denominator_requalification_required_for_release": release_candidate,
        "release_qualified": False,
        "effect_execution_authorized": False,
        "publication_authorized": False,
        "human_summary": {
            "changed_components": len(changes) + len(denominator_changes),
            "retained_claims": counts["RETAIN"],
            "raw_evidence_revalidations": counts["REVALIDATE_RAW_EVIDENCE"],
            "pure_checks_to_rerun": counts["RERUN_PURE_CHECK"],
            "observations_to_refresh": counts["REFRESH_OBSERVATION"],
            "effectful_cases_held": counts["EFFECTFUL_CASE_HELD_FOR_AUTHORIZED_LANE"],
            "full_qualification_claims": counts["FULL_QUALIFICATION"],
        },
        **BOUNDARY,
    }
    return _seal(body, "impact_root")


def validate_requalification_impact(*, before_profile: dict[str, Any],
                                    after_profile: dict[str, Any],
                                    claim_map: dict[str, Any],
                                    value: Any) -> dict[str, Any]:
    require(type(value) is dict and value.get("schema") ==
            "mosaic.ucm.requalification-impact.v0.1",
            "REQUALIFICATION_IMPACT_REFUSED")
    expected = evaluate_requalification_impact(
        before_profile=before_profile, after_profile=after_profile,
        claim_map=claim_map, release_candidate=value.get("release_candidate"),
        current_freshness=value.get("current_freshness"),
        candidate_frozen=value.get("candidate_frozen"),
        review_saturation_root=value.get("review_saturation_root"))
    require(value == expected, "REQUALIFICATION_IMPACT_REFUSED")
    return deepcopy(value)


__all__ = [
    "COMPONENT_ROLES", "CLAIM_CLASSES", "DISPOSITIONS", "FRESHNESS_STATUSES",
    "build_evidence_scope_profile", "validate_evidence_scope_profile",
    "build_claim_dependency_map", "validate_claim_dependency_map",
    "evaluate_requalification_impact", "validate_requalification_impact",
]
