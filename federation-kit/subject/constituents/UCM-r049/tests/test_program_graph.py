from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import pytest

from uclop.canonical import Refusal, root
from ucm.capabilities import invoke
from ucm.program_graph import build_program_graph, program_graph_contract, project_program_graph
from ucm.pippi_tool_context import build_tool_response_context, validate_tool_response_context
from ucm.system import capability_registry
from ucm.review_evidence import build_review_evidence_catalog, build_review_tool_check


def r(label):
    return root(label)


def graph_request():
    subject = r("subject")
    record = build_review_tool_check(check_id="test_program_graph_matrix", subject_root=subject,
        producer_artifact_root=r("matrix-producer"), command_id="test.program-graph-matrix",
        input_roots=[subject], environment_roots=[r("environment")], execution_ordinal=0,
        predecessor_execution_root=None, exit_code=0, semantic_output_root=r("matrix-result"))
    sources = [{"source_kind": "TOOL_CHECK", "record": record}]
    catalog = build_review_evidence_catalog(subject_root=subject, sources=sources)
    nodes = [
        {"node_id": "goal.release", "kind": "GOAL", "title": "Release a bounded successor", "status": "ACTIVE",
         "acceptance_predicate_id": None, "direct_check_id": None, "evidence_roots": [],
         "priority": 100, "risk_reduction": 100, "unblock_value": 100, "estimated_cost": 20, "reason_codes": []},
        {"node_id": "case.matrix", "kind": "ACCEPTANCE_CASE", "title": "Matrix cells are criterion-specific", "status": "CLOSED",
         "acceptance_predicate_id": "predicate.matrix.cells", "direct_check_id": "test_program_graph_matrix",
         "evidence_roots": [record["record_root"]], "priority": 90, "risk_reduction": 90,
         "unblock_value": 90, "estimated_cost": 5, "reason_codes": ["DIRECT_CHECK_PASS"]},
        {"node_id": "work.docs", "kind": "WORK_UNIT", "title": "Document the graph", "status": "READY",
         "acceptance_predicate_id": None, "direct_check_id": None, "evidence_roots": [],
         "priority": 40, "risk_reduction": 20, "unblock_value": 20, "estimated_cost": 3, "reason_codes": []},
        {"node_id": "work.matrix", "kind": "WORK_UNIT", "title": "Repair matrix evidence", "status": "CLOSED",
         "acceptance_predicate_id": None, "direct_check_id": None, "evidence_roots": [r("work-evidence")],
         "priority": 80, "risk_reduction": 80, "unblock_value": 80, "estimated_cost": 8, "reason_codes": []},
    ]
    edges = [
        {"edge_id": "edge.address", "kind": "ADDRESSES", "source_id": "work.matrix", "target_id": "case.matrix", "evidence_root": r("edge-evidence")},
        {"edge_id": "edge.prerequisite", "kind": "PREREQUISITE", "source_id": "work.matrix", "target_id": "work.docs", "evidence_root": None},
        {"edge_id": "edge.refine", "kind": "REFINES_AND", "source_id": "goal.release", "target_id": "case.matrix", "evidence_root": None},
    ]
    return {
        "graph_id": "ucm.r041.program",
        "specification": {"objective": "Close the r039-r040 review loop without losing history", "outcome_ids": ["outcome.release"]},
        "cm1": {"required_acceptance_case_ids": ["case.matrix"], "closure_requires_evidence": True,
                "prerequisite_acyclic": True, "unknown_status_fails_closed": True},
        "cm2": {"ranking": ["PRIORITY", "RISK_REDUCTION", "UNBLOCK_VALUE", "ESTIMATED_COST"],
                "tie_break": "NODE_ID_ASCENDING"},
        "instance_configuration": {"project_root": r("project"), "subject_root": subject,
                "journal_head_root": r("journal"), "standards_root": r("standards"),
                "owner_role_ids": ["role.governor"], "environment_roots": [r("environment")],
                "budget": {"maximum_active_work": 3, "maximum_estimated_cost": 100},
                "review_evidence_catalog": catalog,
                "review_evidence_sources": sources,
                "expected_review_evidence_catalog_root": catalog["catalog_root"]},
        "predecessor_graph_root": None, "nodes": nodes, "edges": edges,
    }


def test_program_graph_projects_ready_work_and_never_authorizes():
    graph = build_program_graph(**graph_request())
    projection = project_program_graph(graph, graph["graph_root"])
    assert projection["next_work_id"] == "work.docs"
    assert projection["projection_grants_authority"] is False
    assert graph["progress_is_evidence"] is False
    assert projection["agent_context"]["context_is_authority"] is False
    assert "PROGRAM_GRAPH_DISCIPLINE" in projection["agent_context"]["selected_rule_ids"]


def test_program_graph_refuses_unproven_acceptance_closure():
    request = graph_request()
    request["nodes"][1]["evidence_roots"] = []
    with pytest.raises(Refusal, match="PROGRAM_GRAPH_ACCEPTANCE_CLOSURE_UNPROVEN"):
        build_program_graph(**request)


def test_program_graph_refuses_prerequisite_cycle():
    request = graph_request()
    request["edges"].append({"edge_id": "edge.cycle", "kind": "PREREQUISITE",
                              "source_id": "work.docs", "target_id": "work.matrix", "evidence_root": None})
    with pytest.raises(Refusal, match="PROGRAM_GRAPH_PREREQUISITE_CYCLE"):
        build_program_graph(**request)


def test_program_graph_public_abi_and_contract():
    registry = capability_registry()
    response = invoke({"schema": "mosaic.ucm.request.v0.2", "surface": "BUILD_PROGRAM_GRAPH",
        "payload": graph_request(), "request_id": "test-program-graph",
        "profile_selection": {"schema": "mosaic.ucm.product-profile-selection.v0.1",
                              "profile_id": "AUTHORING", "capability_registry_root": registry["root"]}})
    assert response["result"]["contract_root"] == program_graph_contract()["contract_root"]


def test_program_graph_refuses_resealed_denominator_without_expected_root():
    graph = build_program_graph(**graph_request())
    smaller = graph_request(); smaller["nodes"] = [row for row in smaller["nodes"] if row["node_id"] != "work.docs"]
    smaller["edges"] = [row for row in smaller["edges"] if "work.docs" not in {row["source_id"], row["target_id"]}]
    resealed = build_program_graph(**smaller)
    with pytest.raises(Refusal, match="PROGRAM_GRAPH_EXPECTED_ROOT_MISMATCH"):
        project_program_graph(resealed, graph["graph_root"])


def test_tool_response_context_refuses_resealed_narrowing_against_expected_root():
    context = build_tool_response_context(surface="PROJECT_PROGRAM_GRAPH",
        rule_ids=["PROGRAM_GRAPH_DISCIPLINE", "TOOL_RESPONSE_CONTEXT_DISCIPLINE"],
        reason_codes=["NEXT_WORK_PROJECTION"], variables={"next_work_id": "work.docs"},
        context_lines=["Preserve the graph denominator.", "Context is neither evidence nor authority."],
        source_roots=[r("graph")])
    narrowed = build_tool_response_context(surface="PROJECT_PROGRAM_GRAPH",
        rule_ids=["PROGRAM_GRAPH_DISCIPLINE", "TOOL_RESPONSE_CONTEXT_DISCIPLINE"],
        reason_codes=["NEXT_WORK_PROJECTION"], variables={"next_work_id": "work.docs"},
        context_lines=["Preserve the graph denominator."], source_roots=[r("graph")])
    with pytest.raises(Refusal, match="PIPPI_RESPONSE_CONTEXT_EXPECTED_ROOT_MISMATCH"):
        validate_tool_response_context(narrowed,
            expected_response_context_root=context["response_context_root"])


def test_operator_preflight_cli_does_not_require_evidence_output_directory():
    runner = Path(__file__).resolve().parents[1] / "tools/run_program_review_r041_tier1.py"
    spec = importlib.util.spec_from_file_location("program_review_r041_tier1_cli", runner)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    parsed = module.parse_args(["--kit-root", ".", "--preflight-only"])
    assert parsed.preflight_only is True
    assert parsed.out_dir is None


def test_operator_control_rehearsal_cli_does_not_require_evidence_output_directory():
    runner = Path(__file__).resolve().parents[1] / "tools/run_program_review_r041_tier1.py"
    spec = importlib.util.spec_from_file_location("program_review_r041_tier1_controls_cli", runner)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    parsed = module.parse_args(["--kit-root", ".", "--controls-only"])
    assert parsed.controls_only is True
    assert parsed.out_dir is None


def test_operator_source_denominator_has_complete_local_import_closure():
    repository = Path(__file__).resolve().parents[1]
    # r041 is a frozen predecessor.  A successor must prove the import closure
    # of its current source rather than laundering that predecessor's smaller
    # denominator into a current-subject claim.
    members = [path for path in (repository / "src").rglob("*.py")
               if "__pycache__" not in path.parts]
    with tempfile.TemporaryDirectory() as raw:
        reconstructed = Path(raw)
        for source in members:
            relative = source.relative_to(repository)
            target = reconstructed / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        statement = ("import sys;sys.path.insert(0," + repr(str(reconstructed / "src")) + ");"
                     "import ucm.program_graph,ucm.typed_review,ucm.pippi_tool_context")
        completed = subprocess.run([sys.executable, "-I", "-B", "-c", statement],
                                   cwd=reconstructed, capture_output=True, text=True)
        assert completed.returncode == 0, completed.stderr

