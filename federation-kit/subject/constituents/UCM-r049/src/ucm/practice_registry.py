"""Telemetry-free constitutional practices and deterministic retrieval.

The registry turns recurring review boundaries into content-addressed,
S/CM1/CM2/IC-typed records.  Retrieval is a pure integer-scored projection;
it can inject relevant context into an agent response, but it grants no
authority and cannot close an acceptance case by itself.
"""
from __future__ import annotations

from copy import deepcopy
import re
from typing import Any

from uclop.canonical import exact_keys, require, require_root, root

from .pippi_global import BOUNDARY
from .pippi_tool_context import build_tool_response_context


PRACTICE_SCHEMA = "mosaic.ucm.pippi-constitutional-practice.v0.1"
REGISTRY_SCHEMA = "mosaic.ucm.pippi-constitutional-practice-registry.v0.1"
SEARCH_SCHEMA = "mosaic.ucm.pippi-constitutional-practice-search.v0.1"
SCAN_SCHEMA = "mosaic.ucm.pippi-boundary-scan.v0.1"
EVALUATION_SCHEMA = "mosaic.ucm.pippi-practice-evaluation.v0.1"
REVIEW_TEMPLATE_SCHEMA = "mosaic.ucm.pippi-practice-review-template.v0.1"


_PRACTICES: tuple[dict[str, Any], ...] = (
    {
        "practice_id": "BOUNDARY_INCOMPLETENESS",
        "title": "Exact boundary completeness",
        "specification": {
            "problem": "A review or execution boundary omits bytes, tools, tests, or generated projections needed to reproduce its claims.",
            "trigger_terms": ["archive", "boundary", "custody", "handoff", "manifest", "missing", "rebuild", "replay", "transport"],
            "scenarios": ["PACKAGING", "RELEASE_PLANNING", "REVIEW"],
        },
        "cm1": {
            "invariant_ids": ["EXACT_SUBJECT_DENOMINATOR", "REQUIRED_MEMBER_CLOSURE", "REPLAY_INPUT_CLOSURE"],
            "prohibited_pattern_ids": ["OMITTED_REQUIRED_MEMBER", "UNDECLARED_EXTERNAL_INPUT"],
            "required_check_kinds": ["BEHAVIORAL_REPLAY", "CLOSED_MANIFEST", "SOURCE_RECONSTITUTION"],
            "refusal_codes": ["PRACTICE_BOUNDARY_INCOMPLETE"],
        },
        "cm2": {"priority": 100, "context_budget": 4, "tie_break": "PRACTICE_ID_ASCENDING"},
        "instance_configuration": {
            "historical_finding_ids": ["R18-01", "R26-02", "R39-03", "R42-04"],
            "review_lane_ids": ["EVIDENCE_CUSTODY", "PACKAGING_RELEASE"],
            "context_lines": [
                "Name the exact subject and complete member denominator before relying on replay or rebuild claims.",
                "A compact index may reference external blobs, but each required blob must be pinned and its absence must be explicit.",
            ],
        },
    },
    {
        "practice_id": "PROJECTION_DRIFT",
        "title": "Generated projection parity",
        "specification": {
            "problem": "Generated registries, documentation, completions, cold boots, or dashboards no longer equal their live semantic source.",
            "trigger_terms": ["abi", "cold", "completion", "docs", "generated", "projection", "registry", "stale"],
            "scenarios": ["PACKAGING", "RELEASE_PLANNING", "TURN_CLOSE"],
        },
        "cm1": {
            "invariant_ids": ["ONE_SEMANTIC_SOURCE", "ALL_DEPENDENT_PROJECTIONS_REGENERATED"],
            "prohibited_pattern_ids": ["STALE_GENERATED_COPY", "PARTIAL_REGISTRY_PROJECTION"],
            "required_check_kinds": ["GENERATOR_CHECK", "LIVE_PROJECTION_EQUALITY"],
            "refusal_codes": ["PRACTICE_PROJECTION_DRIFT"],
        },
        "cm2": {"priority": 90, "context_budget": 3, "tie_break": "PRACTICE_ID_ASCENDING"},
        "instance_configuration": {
            "historical_finding_ids": ["R24-01", "R26-01", "R33-01"],
            "review_lane_ids": ["ARCHITECTURE_CONFORMANCE", "PACKAGING_RELEASE"],
            "context_lines": [
                "Regenerate every dependent projection from the live registry and compare exact canonical output.",
                "A projection that matches its generator can still be incomplete if the generator omits a live surface.",
            ],
        },
    },
    {
        "practice_id": "PROXY_VERIFICATION",
        "title": "Behavioral verification instead of proxies",
        "specification": {
            "problem": "A label, string, count, or locally copied denominator is checked instead of the claimed behavior or invariant.",
            "trigger_terms": ["check", "coverage", "direct", "matrix", "predicate", "proxy", "review", "test", "verify"],
            "scenarios": ["REVIEW", "TESTING", "TURN_CLOSE"],
        },
        "cm1": {
            "invariant_ids": ["CLAIM_PREDICATE_DIRECTLY_EXERCISED", "CHECK_REFERENT_RESOLVES"],
            "prohibited_pattern_ids": ["SOURCE_STRING_ASSERTION", "COUNT_ONLY_COVERAGE", "SYMBOLIC_CHECK_ID"],
            "required_check_kinds": ["BEHAVIORAL_MUTATION", "NEGATIVE_REFUSAL", "REFERENT_RESOLUTION"],
            "refusal_codes": ["PRACTICE_PROXY_VERIFICATION"],
        },
        "cm2": {"priority": 110, "context_budget": 4, "tie_break": "PRACTICE_ID_ASCENDING"},
        "instance_configuration": {
            "historical_finding_ids": ["R39-01", "R40-01", "R40-03", "R41-02", "R42-01", "R42-06"],
            "review_lane_ids": ["FAIL_CLOSED_HARDENING", "SEMANTIC_CORRECTNESS"],
            "context_lines": [
                "Each PASS must exercise the exact predicate it claims; a source string, count, or check label is not behavioral evidence.",
                "Add a negative mutation that would pass the proxy but must fail the real invariant.",
            ],
        },
    },
    {
        "practice_id": "SELF_ATTESTATION",
        "title": "Independent derivation at point of use",
        "specification": {
            "problem": "A consumer trusts a record using an expected root or status taken from that same record.",
            "trigger_terms": ["catalog", "derived", "evidence", "expected", "independent", "receipt", "root", "self", "trust"],
            "scenarios": ["REVIEW", "STATE_TRANSITION", "WORK_SELECTION"],
        },
        "cm1": {
            "invariant_ids": ["EXPECTED_ANCHOR_EXTERNAL_TO_SUBJECT", "DERIVED_RECORD_REBUILT_FROM_SOURCES"],
            "prohibited_pattern_ids": ["SELF_ROOT_EXPECTATION", "CALLER_ASSERTED_DERIVATION"],
            "required_check_kinds": ["SOURCE_REDERIVATION", "EXPECTED_ROOT_SWAP", "SOURCE_RECEIPT_SWAP"],
            "refusal_codes": ["PRACTICE_SELF_ATTESTATION"],
        },
        "cm2": {"priority": 120, "context_budget": 4, "tie_break": "PRACTICE_ID_ASCENDING"},
        "instance_configuration": {
            "historical_finding_ids": ["R28-02", "R42-03", "R42-05"],
            "review_lane_ids": ["EVIDENCE_CUSTODY", "FAIL_CLOSED_HARDENING"],
            "context_lines": [
                "Never take an expected root, status, independence label, or admission decision from the record being validated.",
                "Rebuild derived evidence from the exact carried source receipts at every closure boundary and compare it with an externally bound root.",
            ],
        },
    },
    {
        "practice_id": "SEMANTIC_DENOMINATOR_SHRINKAGE",
        "title": "Declared denominator preservation",
        "specification": {
            "problem": "A test or projection silently narrows the declared requirements, cases, lanes, cells, or members.",
            "trigger_terms": ["acceptance", "case", "cell", "coverage", "denominator", "lane", "matrix", "requirement", "shrink"],
            "scenarios": ["REVIEW", "TESTING", "WORK_SELECTION"],
        },
        "cm1": {
            "invariant_ids": ["DECLARED_DENOMINATOR_ROOT_BOUND", "OMISSION_REFUSED"],
            "prohibited_pattern_ids": ["LOCAL_COPY_COUNT_CHECK", "RESEALED_DENOMINATOR_SHRINK"],
            "required_check_kinds": ["PRODUCT_DENOMINATOR_VALIDATION", "OMISSION_MUTATION"],
            "refusal_codes": ["PRACTICE_DENOMINATOR_SHRINKAGE"],
        },
        "cm2": {"priority": 105, "context_budget": 4, "tie_break": "PRACTICE_ID_ASCENDING"},
        "instance_configuration": {
            "historical_finding_ids": ["CCP13-02", "R39-01", "R42-01"],
            "review_lane_ids": ["ARCHITECTURE_CONFORMANCE", "EVIDENCE_CUSTODY"],
            "context_lines": [
                "Bind the complete declared denominator before evaluating any member and refuse a resealed omission through product code.",
                "A test that shortens its own local list proves only the test, not the product boundary.",
            ],
        },
    },
    {
        "practice_id": "SUBJECT_DRIFT",
        "title": "Exact subject identity",
        "specification": {
            "problem": "Evidence, tests, imports, or carried results refer to predecessor, installed, or workspace bytes instead of the declared subject.",
            "trigger_terms": ["exact", "identity", "import", "installed", "predecessor", "source", "subject", "workspace"],
            "scenarios": ["PACKAGING", "RELEASE_PLANNING", "REVIEW", "TESTING"],
        },
        "cm1": {
            "invariant_ids": ["EVIDENCE_BINDS_EXACT_SUBJECT", "IMPORTS_RESOLVE_INSIDE_SUBJECT"],
            "prohibited_pattern_ids": ["PREDECESSOR_EVIDENCE_REUSE_WITHOUT_EQUALITY", "INSTALLED_PACKAGE_SHADOW"],
            "required_check_kinds": ["IMPORT_ORIGIN_CHECK", "SOURCE_ROOT_BINDING", "BYTE_IDENTITY_PROOF"],
            "refusal_codes": ["PRACTICE_SUBJECT_DRIFT"],
        },
        "cm2": {"priority": 115, "context_budget": 4, "tie_break": "PRACTICE_ID_ASCENDING"},
        "instance_configuration": {
            "historical_finding_ids": ["PPUB-01", "R32-02", "R41-01"],
            "review_lane_ids": ["EVIDENCE_CUSTODY", "PACKAGING_RELEASE"],
            "context_lines": [
                "Pin the exact subject root and verify every imported module, receipt, and carried result resolves to it.",
                "Predecessor evidence may be carried only after full byte-identity of every dependency in the claim closure.",
            ],
        },
    },
    {
        "practice_id": "PROJECTION_STATUS_COHERENCE",
        "title": "Projection status coherence",
        "specification": {
            "problem": "Program, roadmap, campaign, review, operator, and release projections describe the same status axis inconsistently or collapse distinct axes into one terminal label.",
            "trigger_terms": ["campaign", "closed", "goal", "graph", "operator", "projection", "roadmap", "status"],
            "scenarios": ["RELEASE_PLANNING", "REVIEW", "TURN_CLOSE", "WORK_SELECTION"],
        },
        "cm1": {
            "invariant_ids": ["STATUS_AXES_EXPLICIT", "SAME_AXIS_VALUES_COHERENT", "SUCCESSOR_UPDATES_APPEND_ONLY"],
            "prohibited_pattern_ids": ["CONSTRUCTION_PASS_AS_RELEASE_CLOSURE", "CONFLICTING_STATUS_PROJECTIONS", "IN_PLACE_HISTORY_REWRITE"],
            "required_check_kinds": ["CROSS_PROJECTION_RECOMPUTATION", "CONTRADICTORY_STATUS_MUTATION", "SUCCESSOR_STATUS_BINDING"],
            "refusal_codes": ["PRACTICE_PROJECTION_STATUS_INCOHERENT"],
        },
        "cm2": {"priority": 115, "context_budget": 4, "tie_break": "PRACTICE_ID_ASCENDING"},
        "instance_configuration": {
            "historical_finding_ids": ["R42-02", "R43-04"],
            "review_lane_ids": ["ARCHITECTURE_CONFORMANCE", "HUMAN_PROJECTION"],
            "context_lines": [
                "Keep construction, focused qualification, operator, independent review, release, and publication status as separate named axes.",
                "A later observation creates a rooted successor status record; it never rewrites predecessor history or silently closes the overall goal.",
            ],
        },
    },
    {
        "practice_id": "REVIEW_CONVERGENCE",
        "title": "Review-to-repair convergence before freeze",
        "specification": {
            "problem": "Successive repair packages close the latest finding while leaving adjacent review families, lanes, or attacks for later cycles.",
            "trigger_terms": ["convergence", "freeze", "quiet", "repair", "review", "saturation", "serial", "successor"],
            "scenarios": ["PACKAGING", "RELEASE_PLANNING", "REVIEW", "TURN_CLOSE", "WORK_SELECTION"],
        },
        "cm1": {
            "invariant_ids": ["ALL_DEFECT_FAMILIES_CLOSED", "ALL_CLOSURE_EVIDENCE_RESOLVES",
                              "ATTACKS_ARE_OBSERVATIONS_NOT_IDENTIFIERS",
                              "MUTATION_SEQUENCE_DERIVED_FROM_APPEND_ONLY_JOURNAL",
                              "POST_MUTATION_QUIET_WINDOW", "QUIET_PASSES_FORM_ONE_CHAIN",
                              "SAME_EXACT_CANDIDATE_ROOT",
                              "SUCCESSOR_REVIEW_PACKAGING_REQUIRES_FREEZE"],
            "prohibited_pattern_ids": ["CALLER_DECLARED_MUTATION_SEQUENCE", "FABRICATED_RESULT_ROOT",
                                       "HARDCODED_ATTACK_PASS", "PACKAGE_PER_FINDING",
                                       "PRE_MUTATION_QUIET_PASS_REUSE", "SERIAL_REVIEW_TRICKLE"],
            "required_check_kinds": ["ADJACENT_SURFACE_REVIEW", "ATTACK_OBSERVATION_REPLAY",
                                     "DECLARED_ATTACK_DENOMINATOR", "EVIDENCE_PRODUCER_RESOLUTION",
                                     "MUTATION_JOURNAL_REPLAY", "QUIET_PASS_REPLAY"],
            "refusal_codes": ["REVIEW_CONVERGENCE_FREEZE_HELD",
                              "REVIEW_CONVERGENCE_FREEZE_INVALID",
                              "REVIEW_EVIDENCE_TOOL_EXECUTION_UNRESOLVED"],
        },
        "cm2": {"priority": 125, "context_budget": 5, "tie_break": "PRACTICE_ID_ASCENDING"},
        "instance_configuration": {
            "historical_finding_ids": ["R45-01", "R45-02", "R45-03", "R45-04", "R45-05",
                                       "R46-01", "R46-02", "R46-03", "R46-04", "R46-05"],
            "review_lane_ids": ["ARCHITECTURE_CONFORMANCE", "EVIDENCE_CUSTODY", "FAIL_CLOSED_HARDENING", "PACKAGING_RELEASE"],
            "context_lines": [
                "Keep the delivered subject frozen and repair all mapped defect families in one continuing Program Graph.",
                "Do not package a successor until all declared lanes and attacks pass and the post-mutation quiet window completes on one exact candidate root.",
                "Resolve every closure to a carried producer, invocation, and result; labels and literal PASS hashes are not evidence.",
                "Derive mutations and quiet-pass order from append-only predecessor chains; never accept counters asserted by a campaign script.",
                "Do not emit a successor review packet until a packaging-admission record resolves to the exact freeze; held diagnostic packets must be labelled diagnostic.",
            ],
        },
    },
    {
        "practice_id": "SEMANTIC_RECEIPT_DETERMINISM",
        "title": "Semantic receipts exclude volatile diagnostics",
        "specification": {
            "problem": "A semantic receipt hashes elapsed time, local paths, timestamps, or raw console text and therefore changes when the verified outcome does not.",
            "trigger_terms": ["diagnostic", "elapsed", "log", "receipt", "replay", "root", "stderr", "timing"],
            "scenarios": ["PACKAGING", "RELEASE_PLANNING", "REVIEW", "TESTING"],
        },
        "cm1": {
            "invariant_ids": ["SEMANTIC_OUTCOME_CANONICAL", "VOLATILE_DIAGNOSTICS_SEPARATELY_BOUND"],
            "prohibited_pattern_ids": ["ELAPSED_TIME_IN_SEMANTIC_ROOT", "LOCAL_PATH_IN_SEMANTIC_ROOT"],
            "required_check_kinds": ["TIMING_VARIATION_SAME_SEMANTIC_ROOT", "DIAGNOSTIC_MUTATION_SEPARATE_ROOT"],
            "refusal_codes": ["PRACTICE_SEMANTIC_RECEIPT_NONDETERMINISTIC"],
        },
        "cm2": {"priority": 112, "context_budget": 4, "tie_break": "PRACTICE_ID_ASCENDING"},
        "instance_configuration": {
            "historical_finding_ids": ["R44-06"],
            "review_lane_ids": ["EVIDENCE_CUSTODY", "PACKAGING_RELEASE"],
            "context_lines": [
                "Root semantic receipts only over canonical outcomes, identities, predicates, and refusal codes.",
                "Preserve elapsed time and raw console bytes in a separately rooted diagnostic record bound by transport custody.",
            ],
        },
    },
)


def _identifier(value: Any, code: str) -> str:
    require(type(value) is str and bool(value) and value == value.strip()
            and len(value) <= 192
            and all(ch.isalnum() or ch in "._:-/@+" for ch in value), code)
    return value


def _tokens(text: str) -> list[str]:
    return sorted(set(re.findall(r"[a-z0-9]+", text.casefold())))


def _build_practice(raw: dict[str, Any]) -> dict[str, Any]:
    body = {"schema": PRACTICE_SCHEMA, **deepcopy(raw),
            "practice_grants_authority": False, **BOUNDARY}
    return {**body, "practice_root": root(body)}


def build_practice_registry() -> dict[str, Any]:
    practices = sorted((_build_practice(row) for row in _PRACTICES),
                       key=lambda row: row["practice_id"])
    context = build_tool_response_context(
        surface="DISCOVER_CONSTITUTIONAL_PRACTICES",
        rule_ids=["CONSTITUTIONAL_PRACTICE_DISCIPLINE", "TOOL_RESPONSE_CONTEXT_DISCIPLINE"],
        reason_codes=["PRACTICE_REGISTRY_DISCOVERED"],
        variables={"practice_count": len(practices),
                   "practice_ids": [row["practice_id"] for row in practices]},
        context_lines=[
            "Search the registry with the observable task or failure before applying a practice.",
            "A registry record selects context and review obligations; it is not evidence or authority.",
        ],
        source_roots=sorted(row["practice_root"] for row in practices))
    body = {
        "schema": REGISTRY_SCHEMA,
        "revision": "r045",
        "selection_method": "DETERMINISTIC_INTEGER_LEXICAL_RANKING",
        "network_policy": "NETWORK_FORBIDDEN",
        "telemetry_policy": "DISABLED_BY_CONSTRUCTION",
        "practice_count": len(practices),
        "practices": practices,
        "agent_context": context,
        "registry_grants_authority": False,
        **BOUNDARY,
    }
    return {**body, "registry_root": root(body)}


def validate_practice_registry(value: Any, *, expected_registry_root: str) -> dict[str, Any]:
    item = exact_keys(value, {"schema", "revision", "selection_method", "network_policy",
        "telemetry_policy", "practice_count", "practices", "agent_context", "registry_grants_authority",
        "standing", "authority_effect", "real_a5", "g0", "registry_root"})
    require(item["schema"] == REGISTRY_SCHEMA and item["revision"] == "r045"
            and item["network_policy"] == "NETWORK_FORBIDDEN"
            and item["telemetry_policy"] == "DISABLED_BY_CONSTRUCTION"
            and item["registry_grants_authority"] is False
            and item["registry_root"] == require_root(expected_registry_root)
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "PRACTICE_REGISTRY_INVALID")
    require(root({key: row for key, row in item.items() if key != "registry_root"})
            == item["registry_root"], "PRACTICE_REGISTRY_INVALID")
    require(item == build_practice_registry(), "PRACTICE_REGISTRY_DERIVATION_MISMATCH")
    return deepcopy(item)


def search_practices(*, query: str, scenario: str | None = None,
                     limit: int = 3, expected_registry_root: str | None = None) -> dict[str, Any]:
    require(type(query) is str and bool(query.strip()), "PRACTICE_QUERY_REQUIRED")
    require(scenario is None or (type(scenario) is str and bool(scenario)), "PRACTICE_SCENARIO_INVALID")
    require(type(limit) is int and 1 <= limit <= 10, "PRACTICE_LIMIT_INVALID")
    registry = build_practice_registry()
    if expected_registry_root is not None:
        require(registry["registry_root"] == require_root(expected_registry_root),
                "PRACTICE_REGISTRY_ROOT_MISMATCH")
    query_tokens = set(_tokens(query))
    scored = []
    for practice in registry["practices"]:
        spec = practice["specification"]
        title_tokens = set(_tokens(practice["title"]))
        problem_tokens = set(_tokens(spec["problem"]))
        trigger_tokens = set(spec["trigger_terms"])
        score = (20 * len(query_tokens & trigger_tokens)
                 + 8 * len(query_tokens & title_tokens)
                 + 3 * len(query_tokens & problem_tokens)
                 + (25 if scenario in spec["scenarios"] else 0)
                 + practice["cm2"]["priority"])
        if query_tokens & (trigger_tokens | title_tokens | problem_tokens) or scenario in spec["scenarios"]:
            scored.append((score, practice))
    scored.sort(key=lambda row: (-row[0], row[1]["practice_id"]))
    matches = [{"practice_id": row["practice_id"], "practice_root": row["practice_root"],
                "score": score, "title": row["title"],
                "reason_codes": sorted(["LEXICAL_MATCH"] + (["SCENARIO_MATCH"] if scenario in row["specification"]["scenarios"] else []))}
               for score, row in scored[:limit]]
    selected_ids = [row["practice_id"] for row in matches]
    selected_practices = [row for row in registry["practices"] if row["practice_id"] in selected_ids]
    context = build_tool_response_context(
        surface="SEARCH_CONSTITUTIONAL_PRACTICES",
        rule_ids=["CONSTITUTIONAL_PRACTICE_DISCIPLINE", "TOOL_RESPONSE_CONTEXT_DISCIPLINE"],
        reason_codes=["PRACTICE_CONTEXT_SELECTED"] if matches else ["NO_PRACTICE_MATCH"],
        variables={"query": query, "scenario": scenario,
                   "selected_practice_ids": selected_ids},
        context_lines=(
            [line for practice in selected_practices
             for line in practice["instance_configuration"]["context_lines"]]
            if matches else ["No registered practice matched; preserve UNKNOWN and request or author a bounded candidate."]),
        source_roots=sorted([registry["registry_root"]]
                            + [row["practice_root"] for row in selected_practices]))
    body = {"schema": SEARCH_SCHEMA, "registry_root": registry["registry_root"],
            "query": query, "scenario": scenario, "limit": limit, "matches": matches,
            "agent_context": context,
            "selection_grants_authority": False, **BOUNDARY}
    return {**body, "search_root": root(body)}


def explain_practice(*, practice_id: str) -> dict[str, Any]:
    registry = build_practice_registry()
    matches = [row for row in registry["practices"] if row["practice_id"] == practice_id]
    require(len(matches) == 1, "PRACTICE_UNKNOWN")
    practice = matches[0]
    context = build_tool_response_context(
        surface="EXPLAIN_CONSTITUTIONAL_PRACTICE",
        rule_ids=["CONSTITUTIONAL_PRACTICE_DISCIPLINE", "TOOL_RESPONSE_CONTEXT_DISCIPLINE"],
        reason_codes=["PRACTICE_EXPLAINED"],
        variables={"practice_id": practice_id, "practice_root": practice["practice_root"]},
        context_lines=practice["instance_configuration"]["context_lines"],
        source_roots=sorted([practice["practice_root"], registry["registry_root"]]))
    body = {"schema": "mosaic.ucm.pippi-constitutional-practice-explanation.v0.1",
            "registry_root": registry["registry_root"], "practice": practice,
            "agent_context": context, "explanation_grants_authority": False, **BOUNDARY}
    return {**body, "explanation_root": root(body)}


def scan_boundaries(*, artifacts: list[dict[str, str]]) -> dict[str, Any]:
    require(type(artifacts) is list and bool(artifacts), "PRACTICE_SCAN_ARTIFACTS_REQUIRED")
    findings: list[dict[str, Any]] = []
    signatures = (
        ("SELF_ATTESTATION", "SELF_ROOT_EXPECTATION", re.compile(r"expected_[a-z_]*root\s*=\s*[^\n]*\[(?:\"|')?[a-z_]*root")),
        ("PROXY_VERIFICATION", "SOURCE_STRING_ASSERTION", re.compile(r"assert(?:In|NotIn)\s*\([^\n]+(?:source|text|read_text)")),
        ("SEMANTIC_DENOMINATOR_SHRINKAGE", "LOCAL_COPY_COUNT_CHECK", re.compile(r"(?:narrowed|shrunk|shortened)\s*=.*\n.*len\s*\(")),
    )
    normalized = []
    for raw in artifacts:
        item = exact_keys(raw, {"path", "text"})
        require(type(item["path"]) is str and bool(item["path"])
                and type(item["text"]) is str, "PRACTICE_SCAN_ARTIFACT_INVALID")
        normalized.append(item)
        for practice_id, pattern_id, signature in signatures:
            for match in signature.finditer(item["text"]):
                line = item["text"].count("\n", 0, match.start()) + 1
                finding_body = {"practice_id": practice_id, "pattern_id": pattern_id,
                                "path": item["path"], "line": line,
                                "status": "CANDIDATE_REQUIRES_ADJUDICATION"}
                findings.append({**finding_body, "finding_root": root(finding_body)})
    findings.sort(key=lambda row: (row["path"], row["line"], row["practice_id"]))
    registry = build_practice_registry()
    selected_ids = sorted({row["practice_id"] for row in findings})
    context = build_tool_response_context(
        surface="SCAN_CONSTITUTIONAL_BOUNDARIES",
        rule_ids=["CONSTITUTIONAL_PRACTICE_DISCIPLINE", "TOOL_RESPONSE_CONTEXT_DISCIPLINE",
                  "TYPED_REVIEW_DISCIPLINE"],
        reason_codes=["BOUNDARY_CANDIDATES_REQUIRE_ADJUDICATION"] if findings else ["NO_BOUNDARY_SIGNATURE_MATCH"],
        variables={"finding_count": len(findings), "practice_ids": selected_ids},
        context_lines=(
            ["Adjudicate every scan candidate with a behavioral check in a Typed Review lane; a signature match is not proof."]
            if findings else
            ["No registered signature matched; preserve coverage limits and do not infer that the boundary is correct."]),
        source_roots=sorted([registry["registry_root"]] + [row["finding_root"] for row in findings]))
    body = {"schema": SCAN_SCHEMA, "registry_root": registry["registry_root"],
            "artifact_count": len(normalized), "findings": findings,
            "finding_count": len(findings), "scan_is_proof": False,
            "agent_context": context,
            "scan_grants_authority": False, **BOUNDARY}
    return {**body, "scan_root": root(body)}


def build_practice_review_template(*, practice_ids: list[str], subject_root: str) -> dict[str, Any]:
    require(type(practice_ids) is list and practice_ids == sorted(set(practice_ids))
            and bool(practice_ids), "PRACTICE_TEMPLATE_IDS_INVALID")
    registry = build_practice_registry()
    by_id = {row["practice_id"]: row for row in registry["practices"]}
    require(all(row in by_id for row in practice_ids), "PRACTICE_UNKNOWN")
    obligations = []
    lanes: dict[str, list[str]] = {}
    for practice_id in practice_ids:
        practice = by_id[practice_id]
        for lane in practice["instance_configuration"]["review_lane_ids"]:
            lanes.setdefault(lane, []).append(practice_id)
        obligations.append({"practice_id": practice_id,
                            "practice_root": practice["practice_root"],
                            "required_check_kinds": practice["cm1"]["required_check_kinds"],
                            "invariant_ids": practice["cm1"]["invariant_ids"]})
    normalized_subject_root = require_root(subject_root)
    context = build_tool_response_context(
        surface="BUILD_PRACTICE_REVIEW_TEMPLATE",
        rule_ids=["CONSTITUTIONAL_PRACTICE_DISCIPLINE", "TOOL_RESPONSE_CONTEXT_DISCIPLINE",
                  "TYPED_REVIEW_DISCIPLINE"],
        reason_codes=["PRACTICE_OBLIGATIONS_PROJECTED"],
        variables={"practice_ids": practice_ids, "subject_root": normalized_subject_root},
        context_lines=[
            "Translate each practice obligation into a criterion-specific Typed Review predicate and real check id.",
            "The template does not close a review obligation or Program Graph case.",
        ],
        source_roots=sorted([registry["registry_root"], normalized_subject_root]
                            + [by_id[row]["practice_root"] for row in practice_ids]))
    body = {"schema": REVIEW_TEMPLATE_SCHEMA, "registry_root": registry["registry_root"],
            "subject_root": normalized_subject_root,
            "practice_ids": practice_ids,
            "lanes": [{"lane_id": lane, "practice_ids": sorted(ids)} for lane, ids in sorted(lanes.items())],
            "obligations": obligations, "agent_context": context,
            "template_closes_cases": False,
            "template_grants_authority": False, **BOUNDARY}
    return {**body, "template_root": root(body)}


def evaluate_practice_registry() -> dict[str, Any]:
    fixtures = [
        {"fixture_id": "SELF_ROOT_BAD", "practice_id": "SELF_ATTESTATION", "expected_findings": 1,
         "artifacts": [{"path": "consumer.py", "text": "expected_catalog_root=catalog['catalog_root']\n"}]},
        {"fixture_id": "PROXY_BAD", "practice_id": "PROXY_VERIFICATION", "expected_findings": 1,
         "artifacts": [{"path": "test.py", "text": "self.assertIn('required', source)\n"}]},
        {"fixture_id": "CLEAN_GOOD", "practice_id": "SELF_ATTESTATION", "expected_findings": 0,
         "artifacts": [{"path": "consumer.py", "text": "rebuild_catalog(receipts, externally_bound_root)\n"}]},
    ]
    results = []
    for fixture in fixtures:
        scan = scan_boundaries(artifacts=fixture["artifacts"])
        observed = sum(row["practice_id"] == fixture["practice_id"] for row in scan["findings"])
        results.append({"fixture_id": fixture["fixture_id"], "practice_id": fixture["practice_id"],
                        "expected_findings": fixture["expected_findings"], "observed_findings": observed,
                        "status": "PASS" if observed == fixture["expected_findings"] else "FAIL",
                        "scan_root": scan["scan_root"]})
    registry = build_practice_registry()
    status = "PASS" if all(row["status"] == "PASS" for row in results) else "FAIL"
    context = build_tool_response_context(
        surface="EVALUATE_CONSTITUTIONAL_PRACTICES",
        rule_ids=["CONSTITUTIONAL_PRACTICE_DISCIPLINE", "TOOL_RESPONSE_CONTEXT_DISCIPLINE"],
        reason_codes=["PRACTICE_EVALUATION_PASS" if status == "PASS" else "PRACTICE_EVALUATION_FAIL"],
        variables={"fixture_count": len(results), "status": status},
        context_lines=(
            ["The bounded practice fixtures pass; retain their exact denominator and continue broader Typed Review coverage."]
            if status == "PASS" else
            ["A practice fixture failed; hold registry qualification and inspect the exact failed fixture."]),
        source_roots=sorted([registry["registry_root"]] + [row["scan_root"] for row in results]))
    body = {"schema": EVALUATION_SCHEMA,
            "registry_root": registry["registry_root"],
            "fixture_count": len(results), "results": results,
            "status": status, "agent_context": context,
            "evaluation_grants_authority": False, **BOUNDARY}
    return {**body, "evaluation_root": root(body)}
