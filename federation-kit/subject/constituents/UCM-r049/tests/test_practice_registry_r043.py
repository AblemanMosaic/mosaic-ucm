from copy import deepcopy
from pathlib import Path

import pytest

from uclop.canonical import Refusal, root
from ucm.pippi_global import BOUNDARY
from ucm.practice_registry import (build_practice_registry,
    build_practice_review_template, evaluate_practice_registry,
    explain_practice, scan_boundaries, search_practices,
    validate_practice_registry)
from ucm.review_evidence import (build_review_evidence_catalog,
    rederive_review_evidence_catalog)
from ucm.capabilities import invoke
from ucm.system import capability_registry

ROOT = Path(__file__).resolve().parents[1]


def qualification(subject_root, checks):
    body = {"schema": "mosaic.ucm.public-release-qualification.v0.1",
            "status": "PASS", "source_manifest_root": subject_root,
            "test_count": len(checks), "failures": 0, "errors": 0, "skips": 0,
            "test_ids": sorted(checks), **BOUNDARY}
    return {**body, "root": root(body)}


def test_registry_is_telemetry_free_content_addressed_and_typed():
    registry = build_practice_registry()
    assert registry["practice_count"] == 9
    assert registry["network_policy"] == "NETWORK_FORBIDDEN"
    assert registry["telemetry_policy"] == "DISABLED_BY_CONSTRUCTION"
    assert registry["agent_context"]["surface"] == "DISCOVER_CONSTITUTIONAL_PRACTICES"
    assert validate_practice_registry(
        registry, expected_registry_root=registry["registry_root"]) == registry
    for practice in registry["practices"]:
        assert set(("specification", "cm1", "cm2", "instance_configuration")) <= set(practice)
        assert practice["practice_grants_authority"] is False


def test_search_is_deterministic_and_injects_exact_context():
    first = search_practices(query="review trusts its own evidence catalog root", scenario="REVIEW")
    second = search_practices(query="review trusts its own evidence catalog root", scenario="REVIEW")
    assert first == second
    assert first["matches"][0]["practice_id"] == "SELF_ATTESTATION"
    explanation = explain_practice(practice_id="SELF_ATTESTATION")
    assert explanation["agent_context"]["context_is_authority"] is False
    assert "CONSTITUTIONAL_PRACTICE_DISCIPLINE" in explanation["agent_context"]["selected_rule_ids"]


def test_boundary_scanner_finds_known_bad_and_leaves_clean_code_clean():
    bad = scan_boundaries(artifacts=[
        {"path": "consumer.py", "text": "expected_catalog_root=catalog['catalog_root']\n"},
        {"path": "test.py", "text": "self.assertIn('required', source)\n"},
    ])
    assert {row["practice_id"] for row in bad["findings"]} == {
        "SELF_ATTESTATION", "PROXY_VERIFICATION"}
    assert bad["agent_context"]["surface"] == "SCAN_CONSTITUTIONAL_BOUNDARIES"
    clean = scan_boundaries(artifacts=[{"path": "consumer.py",
        "text": "rebuild_catalog(receipts, externally_bound_root)\n"}])
    assert clean["findings"] == []
    assert clean["scan_is_proof"] is False


def test_practice_evaluation_and_review_template_are_bounded():
    evaluation = evaluate_practice_registry()
    assert evaluation["status"] == "PASS"
    assert evaluation["agent_context"]["surface"] == "EVALUATE_CONSTITUTIONAL_PRACTICES"
    template = build_practice_review_template(
        practice_ids=["PROXY_VERIFICATION", "SELF_ATTESTATION"],
        subject_root=root("subject"))
    assert template["template_closes_cases"] is False
    assert template["agent_context"]["surface"] == "BUILD_PRACTICE_REVIEW_TEMPLATE"
    assert {row["lane_id"] for row in template["lanes"]} >= {
        "EVIDENCE_CUSTODY", "FAIL_CLOSED_HARDENING", "SEMANTIC_CORRECTNESS"}


def test_rederived_catalog_refuses_resealed_status_and_independence_laundering():
    subject = root("subject")
    receipt = qualification(subject, ["test.direct"])
    sources = [{"source_kind": "PUBLIC_QUALIFICATION", "record": receipt}]
    catalog = build_review_evidence_catalog(subject_root=subject, sources=sources)
    assert rederive_review_evidence_catalog(catalog=catalog, sources=sources,
        expected_catalog_root=catalog["catalog_root"], expected_subject_root=subject) == catalog
    altered = deepcopy(catalog)
    altered["entries"][0]["independence"] = "INDEPENDENT"
    body = {key: value for key, value in altered.items() if key != "catalog_root"}
    altered["catalog_root"] = root(body)
    with pytest.raises(Refusal, match="REVIEW_EVIDENCE_DERIVED_ROOT_MISMATCH"):
        rederive_review_evidence_catalog(catalog=altered, sources=sources,
            expected_catalog_root=altered["catalog_root"], expected_subject_root=subject)


def test_practice_registry_public_abi_matches_direct_builder():
    registry = capability_registry()
    result = invoke({"schema": "mosaic.ucm.request.v0.2",
        "surface": "SEARCH_CONSTITUTIONAL_PRACTICES",
        "payload": {"query": "proxy test review", "scenario": "REVIEW", "limit": 2,
                    "expected_registry_root": build_practice_registry()["registry_root"]},
        "request_id": "practice-search-test",
        "profile_selection": {"schema": "mosaic.ucm.product-profile-selection.v0.1",
            "profile_id": "AUTHORING", "capability_registry_root": registry["root"]}})
    assert result["result"] == search_practices(query="proxy test review", scenario="REVIEW",
        limit=2, expected_registry_root=build_practice_registry()["registry_root"])


def test_agent_skills_bind_practices_review_graph_and_machinery_crystallization():
    mediated = (ROOT / "skill/ucm-pippi-mediated-agent/SKILL.md").read_text(encoding="utf-8")
    practice = (ROOT / "skill/ucm-pippi-mediated-agent/references/constitutional-practice-registry.md").read_text(encoding="utf-8")
    machinery = (ROOT / "skill/ucm-workflow-crystallization/SKILL.md").read_text(encoding="utf-8")
    assert "references/constitutional-practice-registry.md" in mediated
    assert "Program Graph" in mediated and "Typed Review" in mediated
    assert "Pippi: machinery check." in machinery
    assert "Constitutional Practice Registry" in machinery
    assert "tool-response context" in practice
