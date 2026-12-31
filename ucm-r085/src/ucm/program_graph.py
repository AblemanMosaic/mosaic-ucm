"""Content-addressed P/PPI roadmap and goal graph.

The graph is an information-only projection.  It records what work is ready,
blocked, or closed, but it never authorizes execution or treats progress as
evidence.  Its four constitutional layers are explicit in every record:
S (vocabulary and outcomes), CM1 (hard closure rules), CM2 (ranking), and IC
(the exact project instance).
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from uclop.canonical import exact_keys, require, require_root, root

from .pippi_global import BOUNDARY
from .pippi_tool_context import build_tool_response_context
from .review_evidence import rederive_review_evidence_catalog, resolve_review_check


CONTRACT_SCHEMA = "mosaic.ucm.pippi-program-graph-contract.v0.2"
GRAPH_SCHEMA = "mosaic.ucm.pippi-program-graph.v0.2"
PROJECTION_SCHEMA = "mosaic.ucm.pippi-program-graph-projection.v0.2"

NODE_KINDS = {
    "GOAL", "STAGE", "ACCEPTANCE_CASE", "WORK_UNIT", "FINDING",
    "DECISION", "ARTIFACT", "EVIDENCE", "BLOCKER",
}
EDGE_KINDS = {
    "REFINES_AND", "REFINES_OR", "PREREQUISITE", "BLOCKS", "ADDRESSES",
    "PRODUCES", "SUPPORTS", "SUPERSEDES", "RELATED_TO",
}
STATUSES = {"PLANNED", "READY", "ACTIVE", "BLOCKED", "HELD", "CLOSED", "SUPERSEDED"}
RANKING_METRICS = {"PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"}


def _identifier(value: Any, code: str) -> str:
    require(type(value) is str and bool(value) and value == value.strip()
            and len(value) <= 192
            and all(ch.isalnum() or ch in "._:-/@+" for ch in value), code)
    return value


def _text(value: Any, code: str, maximum: int = 16384) -> str:
    require(type(value) is str and bool(value.strip())
            and len(value.encode("utf-8")) <= maximum, code)
    return value


def _ids(values: Any, code: str, *, allow_empty: bool = True) -> list[str]:
    require(type(values) is list and (allow_empty or bool(values)), code)
    result = [_identifier(value, code) for value in values]
    require(result == sorted(set(result)), code)
    return result


def _roots(values: Any, code: str, *, allow_empty: bool = True) -> list[str]:
    require(type(values) is list and (allow_empty or bool(values)), code)
    result = [require_root(value) for value in values]
    require(result == sorted(set(result)), code)
    return result


def program_graph_contract() -> dict[str, Any]:
    body = {
        "schema": CONTRACT_SCHEMA,
        "specification": {
            "node_kinds": sorted(NODE_KINDS),
            "edge_kinds": sorted(EDGE_KINDS),
            "status_vocabulary": sorted(STATUSES),
            "semantic_role": "TEMPORAL_PROJECT_AND_PROCESS_GUIDANCE",
        },
        "cm1": {
            "prerequisite_subgraph_acyclic": True,
            "closed_acceptance_case_requires_direct_check_and_evidence": True,
            "closed_work_unit_requires_closed_acceptance_case": True,
            "unknown_dependency_fails_closed": True,
            "progress_is_not_evidence": True,
            "graph_grants_authority": False,
        },
        "cm2": {
            "ranking_is_lexicographic": True,
            "ranking_metrics": sorted(RANKING_METRICS),
            "ranking_never_overrides_cm1": True,
        },
        "instance_configuration": {
            "required_roots": ["project_root", "subject_root", "journal_head_root", "standards_root",
                               "review_evidence_catalog_root"],
            "environment_and_owner_bindings_required": True,
            "budget_is_descriptive_not_authorizing": True,
        },
        **BOUNDARY,
    }
    return {**body, "contract_root": root(body)}


def _normalize_node(raw: Any) -> dict[str, Any]:
    item = exact_keys(raw, {
        "node_id", "kind", "title", "status", "acceptance_predicate_id",
        "direct_check_id", "evidence_roots", "priority", "risk_reduction",
        "unblock_value", "estimated_cost", "reason_codes",
    })
    kind = item["kind"]
    require(kind in NODE_KINDS and item["status"] in STATUSES, "PROGRAM_GRAPH_NODE_CLASS_INVALID")
    predicate = item["acceptance_predicate_id"]
    check = item["direct_check_id"]
    require(predicate is None or type(predicate) is str, "PROGRAM_GRAPH_PREDICATE_INVALID")
    require(check is None or type(check) is str, "PROGRAM_GRAPH_CHECK_INVALID")
    if predicate is not None:
        predicate = _identifier(predicate, "PROGRAM_GRAPH_PREDICATE_INVALID")
    if check is not None:
        check = _identifier(check, "PROGRAM_GRAPH_CHECK_INVALID")
    for field in ("priority", "risk_reduction", "unblock_value", "estimated_cost"):
        require(type(item[field]) is int and 0 <= item[field] <= 1_000_000,
                "PROGRAM_GRAPH_RANKING_VALUE_INVALID", detail=field)
    evidence = _roots(item["evidence_roots"], "PROGRAM_GRAPH_EVIDENCE_ROOTS_INVALID")
    if kind == "ACCEPTANCE_CASE" and item["status"] == "CLOSED":
        require(predicate is not None and check is not None and bool(evidence),
                "PROGRAM_GRAPH_ACCEPTANCE_CLOSURE_UNPROVEN")
    return {
        "node_id": _identifier(item["node_id"], "PROGRAM_GRAPH_NODE_ID_INVALID"),
        "kind": kind,
        "title": _text(item["title"], "PROGRAM_GRAPH_NODE_TITLE_INVALID", 1024),
        "status": item["status"],
        "acceptance_predicate_id": predicate,
        "direct_check_id": check,
        "evidence_roots": evidence,
        "priority": item["priority"],
        "risk_reduction": item["risk_reduction"],
        "unblock_value": item["unblock_value"],
        "estimated_cost": item["estimated_cost"],
        "reason_codes": _ids(item["reason_codes"], "PROGRAM_GRAPH_REASON_CODES_INVALID"),
    }


def _normalize_edge(raw: Any) -> dict[str, Any]:
    item = exact_keys(raw, {"edge_id", "kind", "source_id", "target_id", "evidence_root"})
    require(item["kind"] in EDGE_KINDS, "PROGRAM_GRAPH_EDGE_KIND_INVALID")
    evidence = item["evidence_root"]
    require(evidence is None or type(evidence) is str, "PROGRAM_GRAPH_EDGE_EVIDENCE_INVALID")
    return {
        "edge_id": _identifier(item["edge_id"], "PROGRAM_GRAPH_EDGE_ID_INVALID"),
        "kind": item["kind"],
        "source_id": _identifier(item["source_id"], "PROGRAM_GRAPH_EDGE_SOURCE_INVALID"),
        "target_id": _identifier(item["target_id"], "PROGRAM_GRAPH_EDGE_TARGET_INVALID"),
        "evidence_root": None if evidence is None else require_root(evidence),
    }


def _require_acyclic(nodes: set[str], edges: list[dict[str, Any]]) -> None:
    adjacency = {node: [] for node in nodes}
    indegree = {node: 0 for node in nodes}
    for edge in edges:
        if edge["kind"] not in {"PREREQUISITE", "REFINES_AND", "REFINES_OR"}:
            continue
        adjacency[edge["source_id"]].append(edge["target_id"])
        indegree[edge["target_id"]] += 1
    ready = sorted(node for node, degree in indegree.items() if degree == 0)
    seen = 0
    while ready:
        node = ready.pop(0); seen += 1
        for target in sorted(adjacency[node]):
            indegree[target] -= 1
            if indegree[target] == 0:
                ready.append(target); ready.sort()
    require(seen == len(nodes), "PROGRAM_GRAPH_PREREQUISITE_CYCLE")


def build_program_graph(*, graph_id: str, specification: dict[str, Any],
                        cm1: dict[str, Any], cm2: dict[str, Any],
                        instance_configuration: dict[str, Any],
                        predecessor_graph_root: str | None,
                        nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> dict[str, Any]:
    spec = exact_keys(specification, {"objective", "outcome_ids"})
    hard = exact_keys(cm1, {"required_acceptance_case_ids", "closure_requires_evidence",
                            "prerequisite_acyclic", "unknown_status_fails_closed"})
    preference = exact_keys(cm2, {"ranking", "tie_break"})
    instance = exact_keys(instance_configuration, {
        "project_root", "subject_root", "journal_head_root", "standards_root",
        "owner_role_ids", "environment_roots", "budget", "review_evidence_catalog",
        "review_evidence_sources", "expected_review_evidence_catalog_root",
    })
    require(all(type(hard[key]) is bool for key in ("closure_requires_evidence",
            "prerequisite_acyclic", "unknown_status_fails_closed")), "PROGRAM_GRAPH_CM1_INVALID")
    require(all(hard[key] for key in hard if key != "required_acceptance_case_ids"),
            "PROGRAM_GRAPH_CM1_WEAKENING_REFUSED")
    ranking = preference["ranking"]
    require(type(ranking) is list and bool(ranking) and len(ranking) == len(set(ranking))
            and all(metric in RANKING_METRICS for metric in ranking), "PROGRAM_GRAPH_CM2_INVALID")
    require(preference["tie_break"] == "NODE_ID_ASCENDING", "PROGRAM_GRAPH_CM2_INVALID")
    for field in ("project_root", "subject_root", "journal_head_root", "standards_root"):
        require_root(instance[field])
    budget = exact_keys(instance["budget"], {"maximum_active_work", "maximum_estimated_cost"})
    require(all(type(value) is int and value >= 0 for value in budget.values()), "PROGRAM_GRAPH_BUDGET_INVALID")
    normalized_nodes = sorted((_normalize_node(row) for row in nodes), key=lambda row: row["node_id"])
    catalog = rederive_review_evidence_catalog(
        catalog=instance["review_evidence_catalog"],
        sources=instance["review_evidence_sources"],
        expected_catalog_root=instance["expected_review_evidence_catalog_root"],
        expected_subject_root=instance["subject_root"])
    for node in normalized_nodes:
        if node["kind"] == "ACCEPTANCE_CASE" and node["status"] == "CLOSED":
            resolve_review_check(catalog=catalog, expected_catalog_root=catalog["catalog_root"],
                expected_subject_root=instance["subject_root"], check_id=node["direct_check_id"],
                evidence_roots=node["evidence_roots"], minimum_independence="BUILDER")
    node_ids = [row["node_id"] for row in normalized_nodes]
    require(node_ids == sorted(set(node_ids)) and bool(node_ids), "PROGRAM_GRAPH_NODE_SET_INVALID")
    normalized_edges = sorted((_normalize_edge(row) for row in edges), key=lambda row: row["edge_id"])
    edge_ids = [row["edge_id"] for row in normalized_edges]
    require(edge_ids == sorted(set(edge_ids)), "PROGRAM_GRAPH_EDGE_SET_INVALID")
    known = set(node_ids)
    require(all(edge["source_id"] in known and edge["target_id"] in known
                and edge["source_id"] != edge["target_id"] for edge in normalized_edges),
            "PROGRAM_GRAPH_EDGE_ENDPOINT_INVALID")
    _require_acyclic(known, normalized_edges)
    required_cases = _ids(hard["required_acceptance_case_ids"], "PROGRAM_GRAPH_REQUIRED_CASES_INVALID")
    by_id = {row["node_id"]: row for row in normalized_nodes}
    require(all(case in by_id and by_id[case]["kind"] == "ACCEPTANCE_CASE" for case in required_cases),
            "PROGRAM_GRAPH_REQUIRED_CASE_UNKNOWN")
    addressed = {edge["source_id"]: edge["target_id"] for edge in normalized_edges
                 if edge["kind"] == "ADDRESSES"}
    for node in normalized_nodes:
        if node["kind"] == "WORK_UNIT" and node["status"] == "CLOSED":
            target = addressed.get(node["node_id"])
            require(target is not None and by_id[target]["kind"] == "ACCEPTANCE_CASE"
                    and by_id[target]["status"] == "CLOSED", "PROGRAM_GRAPH_WORK_CLOSURE_UNPROVEN")
    predecessor = None if predecessor_graph_root is None else require_root(predecessor_graph_root)
    body = {
        "schema": GRAPH_SCHEMA,
        "graph_id": _identifier(graph_id, "PROGRAM_GRAPH_ID_INVALID"),
        "contract_root": program_graph_contract()["contract_root"],
        "specification": {"objective": _text(spec["objective"], "PROGRAM_GRAPH_OBJECTIVE_INVALID"),
                          "outcome_ids": _ids(spec["outcome_ids"], "PROGRAM_GRAPH_OUTCOMES_INVALID", allow_empty=False)},
        "cm1": {**hard, "required_acceptance_case_ids": required_cases},
        "cm2": {"ranking": ranking, "tie_break": preference["tie_break"]},
        "instance_configuration": {
            **{key: instance[key] for key in ("project_root", "subject_root", "journal_head_root", "standards_root")},
            "owner_role_ids": _ids(instance["owner_role_ids"], "PROGRAM_GRAPH_OWNERS_INVALID", allow_empty=False),
            "environment_roots": _roots(instance["environment_roots"], "PROGRAM_GRAPH_ENVIRONMENTS_INVALID", allow_empty=False),
            "budget": deepcopy(budget),
            "review_evidence_catalog": deepcopy(catalog),
            "review_evidence_sources": deepcopy(instance["review_evidence_sources"]),
            "expected_review_evidence_catalog_root": require_root(
                instance["expected_review_evidence_catalog_root"]),
        },
        "predecessor_graph_root": predecessor,
        "nodes": normalized_nodes,
        "edges": normalized_edges,
        "progress_is_evidence": False,
        "execution_authorized": False,
        **BOUNDARY,
    }
    return {**body, "graph_root": root(body)}


def validate_program_graph(value: Any, *, expected_graph_root: str | None = None,
                           expected_review_evidence_catalog_root: str | None = None,
                           expected_subject_root: str | None = None) -> dict[str, Any]:
    item = exact_keys(value, {
        "schema", "graph_id", "contract_root", "specification", "cm1", "cm2",
        "instance_configuration", "predecessor_graph_root", "nodes", "edges",
        "progress_is_evidence", "execution_authorized", "standing", "authority_effect",
        "real_a5", "g0", "graph_root",
    })
    require(item["schema"] == GRAPH_SCHEMA and item["contract_root"] == program_graph_contract()["contract_root"]
            and item["progress_is_evidence"] is False and item["execution_authorized"] is False
            and all(item[key] == value for key, value in BOUNDARY.items()), "PROGRAM_GRAPH_INVALID")
    rebuilt = build_program_graph(**{key: item[key] for key in (
        "graph_id", "specification", "cm1", "cm2", "instance_configuration",
        "predecessor_graph_root", "nodes", "edges")})
    require(item == rebuilt, "PROGRAM_GRAPH_INVALID")
    if expected_graph_root is not None:
        require(item["graph_root"] == require_root(expected_graph_root),
                "PROGRAM_GRAPH_EXPECTED_ROOT_MISMATCH")
    if expected_review_evidence_catalog_root is not None:
        require(item["instance_configuration"]["expected_review_evidence_catalog_root"]
                == require_root(expected_review_evidence_catalog_root),
                "PROGRAM_GRAPH_EVIDENCE_CATALOG_ROOT_MISMATCH")
    if expected_subject_root is not None:
        require(item["instance_configuration"]["subject_root"]
                == require_root(expected_subject_root),
                "PROGRAM_GRAPH_SUBJECT_ROOT_MISMATCH")
    return deepcopy(item)


def project_program_graph(graph: dict[str, Any], expected_graph_root: str,
                          *, expected_review_evidence_catalog_root: str | None = None,
                          expected_subject_root: str | None = None) -> dict[str, Any]:
    """Project a graph and state whether its closure anchors are external.

    Structural validation remains useful for informational navigation, but it
    must not be confused with an externally anchored closure claim.  A governed
    consumer supplies both expected roots.  Omitting either produces an
    explicitly ``UNANCHORED_INFORMATIONAL`` projection.
    """
    anchors_supplied = (expected_review_evidence_catalog_root is not None
                        and expected_subject_root is not None)
    require((expected_review_evidence_catalog_root is None)
            == (expected_subject_root is None),
            "PROGRAM_GRAPH_PARTIAL_ANCHOR_SET")
    value = validate_program_graph(
        graph, expected_graph_root=expected_graph_root,
        expected_review_evidence_catalog_root=expected_review_evidence_catalog_root,
        expected_subject_root=expected_subject_root)
    nodes = {row["node_id"]: row for row in value["nodes"]}
    prerequisites: dict[str, list[str]] = {node_id: [] for node_id in nodes}
    blockers: dict[str, list[str]] = {node_id: [] for node_id in nodes}
    for edge in value["edges"]:
        if edge["kind"] == "PREREQUISITE":
            prerequisites[edge["target_id"]].append(edge["source_id"])
        elif edge["kind"] == "BLOCKS":
            blockers[edge["target_id"]].append(edge["source_id"])
    ready, blocked = [], []
    for node in value["nodes"]:
        if node["kind"] != "WORK_UNIT" or node["status"] in {"CLOSED", "SUPERSEDED"}:
            continue
        unmet = sorted(item for item in prerequisites[node["node_id"]] if nodes[item]["status"] != "CLOSED")
        active_blockers = sorted(item for item in blockers[node["node_id"]]
                                 if nodes[item]["status"] not in {"CLOSED", "SUPERSEDED"})
        if unmet or active_blockers or node["status"] in {"BLOCKED", "HELD"}:
            blocked.append({"node_id": node["node_id"], "unmet_prerequisites": unmet,
                            "active_blockers": active_blockers})
        else:
            ready.append(node)
    directions = {"PRIORITY": -1, "RISK_REDUCTION": -1, "UNBLOCK_VALUE": -1, "ESTIMATED_COST": 1}
    fields = {"PRIORITY": "priority", "RISK_REDUCTION": "risk_reduction",
              "UNBLOCK_VALUE": "unblock_value", "ESTIMATED_COST": "estimated_cost"}
    ranking = value["cm2"]["ranking"]
    ready.sort(key=lambda row: tuple(directions[m] * row[fields[m]] for m in ranking) + (row["node_id"],))
    agent_context = build_tool_response_context(
        surface="PROJECT_PROGRAM_GRAPH",
        rule_ids=["ACCEPTANCE_CASE_SELECTION", "PROGRAM_GRAPH_DISCIPLINE", "TOOL_RESPONSE_CONTEXT_DISCIPLINE"],
        reason_codes=sorted(["PROGRAM_STATE_PROJECTED", "WORK_SELECTION_CONTEXT_REQUIRED",
                             "EXTERNAL_ANCHORS_VERIFIED" if anchors_supplied
                             else "UNANCHORED_INFORMATIONAL_PROJECTION"]),
        variables={"graph_root": value["graph_root"], "subject_root": value["instance_configuration"]["subject_root"],
                   "next_work_id": None if not ready else ready[0]["node_id"],
                   "ready_work_count": len(ready), "blocked_work_count": len(blocked)},
        context_lines=[
            "Work only on an eligible node and name the acceptance case it directly closes.",
            "CM2 ranking orders eligible work; it never overrides a CM1 prerequisite, blocker, hold, or missing proof.",
            "Progress is not evidence, and this projection grants no execution authority.",
            ("Expected subject and evidence-catalog roots were supplied externally."
             if anchors_supplied else
             "No external subject/catalog anchors were supplied; this projection is informational only."),
        ], source_roots=sorted({value["contract_root"], value["graph_root"],
                               value["instance_configuration"]["standards_root"]}))
    body = {
        "schema": PROJECTION_SCHEMA,
        "graph_root": value["graph_root"],
        "subject_root": value["instance_configuration"]["subject_root"],
        "counts": {status: sum(row["status"] == status for row in value["nodes"]) for status in sorted(STATUSES)},
        "ready_work_ids": [row["node_id"] for row in ready],
        "blocked_work": blocked,
        "next_work_id": None if not ready else ready[0]["node_id"],
        "required_acceptance_cases": [{"node_id": case, "status": nodes[case]["status"]}
                                      for case in value["cm1"]["required_acceptance_case_ids"]],
        "anchor_status": "EXTERNAL_ANCHORED" if anchors_supplied else "UNANCHORED_INFORMATIONAL",
        "closure_claim_permitted": anchors_supplied,
        "projection_grants_authority": False,
        "agent_context": agent_context,
        **BOUNDARY,
    }
    return {**body, "projection_root": root(body)}
