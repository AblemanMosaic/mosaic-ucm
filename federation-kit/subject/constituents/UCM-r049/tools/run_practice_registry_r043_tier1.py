#!/usr/bin/env python3
"""Builder-authored, operator-runnable r043 practice-registry Tier 1 court."""
from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

FIXED = (1980, 1, 1, 0, 0, 0)
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verify_kit(root_path):
    kit = Path(root_path).resolve(); manifest = load(kit / "KIT-MANIFEST.json")
    body = {key: value for key, value in manifest.items() if key != "manifest_root"}
    if manifest.get("manifest_root") != sha(canonical(body)):
        raise ValueError("KIT_MANIFEST_ROOT_INVALID")
    rows = manifest.get("members")
    if not isinstance(rows, list) or len(rows) != manifest.get("member_count"):
        raise ValueError("KIT_MANIFEST_DENOMINATOR_INVALID")
    expected = {row["path"] for row in rows}
    observed = {path.relative_to(kit).as_posix() for path in kit.rglob("*")
                if path.is_file() and path.name != "KIT-MANIFEST.json"
                and "__pycache__" not in path.parts and path.suffix != ".pyc"}
    if expected != observed:
        raise ValueError("KIT_MEMBER_SET_INVALID")
    for row in rows:
        member = PurePosixPath(row["path"])
        if member.is_absolute() or ".." in member.parts or "\\" in row["path"]:
            raise ValueError("KIT_MEMBER_PATH_INVALID")
        raw = (kit / member).read_bytes()
        if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
            raise ValueError("KIT_MEMBER_HASH_INVALID:" + row["path"])
    return manifest


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args(argv)
    if not args.preflight_only and args.out_dir is None:
        parser.error("--out-dir is required unless --preflight-only is used")
    return args


def write_evidence(out_dir, result, cases):
    rows = {"TIER1-RESULT.json": canonical(result) + b"\n",
            "CASES.json": canonical({"cases": cases}) + b"\n"}
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as archive:
        for name, raw in sorted(rows.items()):
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    raw = output.getvalue(); destination = Path(out_dir).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / ("UCM-r043-PRACTICE-REGISTRY-TIER1-EVIDENCE-" +
                          result["court_root"][:16] + ".zip")
    path.write_bytes(raw)
    return path, sha(raw)


def main(argv=None):
    args = parse_args(argv); kit = args.kit_root.resolve(); manifest = verify_kit(kit)
    if args.preflight_only:
        print(json.dumps({"status": "PASS", "operator_kit_root": manifest["manifest_root"],
            "member_count": manifest["member_count"], "subject_imports": 0,
            "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
        return 0
    sys.dont_write_bytecode = True; sys.path.insert(0, str(kit / "src"))
    from uclop.canonical import Refusal
    from ucm.practice_registry import (build_practice_registry,
        build_practice_review_template, evaluate_practice_registry,
        explain_practice, scan_boundaries, search_practices,
        validate_practice_registry)
    from ucm.program_graph import project_program_graph, validate_program_graph
    from ucm.review_evidence import rederive_review_evidence_catalog
    from ucm.typed_review import evaluate_typed_review, validate_typed_review_plan

    cases = []
    def case(case_id, passed, detail=""):
        row = {"case_id": case_id, "status": "PASS" if passed else "FAIL",
               "detail_code": detail or ("EXPECTED_RESULT" if passed else "UNEXPECTED_RESULT")}
        cases.append(row); print(f"[case {len(cases):03d}] {case_id}: {row['status']}", flush=True)
        print(f"[summary] completed={len(cases)} failed={sum(r['status']=='FAIL' for r in cases)}", flush=True)

    qualification = load(kit / "evidence/practice-registry-r043/POSITIVE-QUALIFICATION.json")
    qbody = {key: value for key, value in qualification.items() if key != "root"}
    subject = qualification.get("source_manifest_root")
    case("CONTROL-KIT-CUSTODY", True)
    case("CONTROL-QUALIFICATION", qualification.get("status") == "PASS"
         and qualification.get("root") == sha(canonical(qbody))
         and qualification.get("engineering_revision") == "r043")
    registry = build_practice_registry()
    stored_registry = load(kit / "spec/PIPPI-CONSTITUTIONAL-PRACTICE-REGISTRY.json")
    case("CONTROL-PRACTICE-REGISTRY", stored_registry == registry
         and validate_practice_registry(stored_registry,
             expected_registry_root=stored_registry["registry_root"]) == stored_registry)
    first = search_practices(query="review trusts its own catalog root", scenario="REVIEW")
    second = search_practices(query="review trusts its own catalog root", scenario="REVIEW")
    case("CONTROL-DETERMINISTIC-RETRIEVAL", first == second
         and first["matches"][0]["practice_id"] == "SELF_ATTESTATION")
    outputs = [registry, first, explain_practice(practice_id="SELF_ATTESTATION"),
        scan_boundaries(artifacts=[{"path": "consumer.py",
            "text": "expected_catalog_root=catalog['catalog_root']\n"}]),
        build_practice_review_template(practice_ids=["SELF_ATTESTATION"],
            subject_root=subject), evaluate_practice_registry()]
    case("CONTROL-TOOL-RESPONSE-CONTEXT", all(isinstance(row.get("agent_context"), dict)
         and row["agent_context"].get("context_is_authority") is False for row in outputs))
    scan = outputs[3]
    case("CONTROL-BOUNDARY-SCAN", scan["findings"][0]["practice_id"] == "SELF_ATTESTATION"
         and scan["scan_is_proof"] is False)
    sources = load(kit / "campaign/practice-registry-r043/REVIEW-EVIDENCE-SOURCES.json")["sources"]
    catalog = load(kit / "campaign/practice-registry-r043/REVIEW-EVIDENCE-CATALOG.json")
    derived = rederive_review_evidence_catalog(catalog=catalog, sources=sources,
        expected_catalog_root=catalog["catalog_root"], expected_subject_root=subject)
    case("CONTROL-EVIDENCE-REDERIVATION", derived == catalog)
    altered = json.loads(json.dumps(catalog)); altered["entries"][0]["independence"] = "INDEPENDENT"
    altered_body = {key: value for key, value in altered.items() if key != "catalog_root"}
    altered["catalog_root"] = sha(canonical(altered_body))
    refused = False
    try:
        rederive_review_evidence_catalog(catalog=altered, sources=sources,
            expected_catalog_root=altered["catalog_root"], expected_subject_root=subject)
    except Refusal:
        refused = True
    case("CATALOG-RESEALED-INDEPENDENCE-LAUNDERING", refused)
    plan = load(kit / "campaign/practice-registry-r043/TYPED-REVIEW-PLAN.json")
    passes = load(kit / "campaign/practice-registry-r043/TYPED-REVIEW-PASSES.json")["passes"]
    expected_evaluation = load(kit / "campaign/practice-registry-r043/TYPED-REVIEW-EVALUATION.json")
    evaluation = evaluate_typed_review(plan=validate_typed_review_plan(plan),
        expected_plan_root=plan["review_plan_root"], passes=passes, findings=[],
        evidence_catalog=catalog, evidence_sources=sources,
        expected_evidence_catalog_root=catalog["catalog_root"])
    case("CONTROL-TYPED-REVIEW-TURN", evaluation == expected_evaluation
         and evaluation["saturation_status"] == "CONSTRUCTION_SATURATED_FOR_DECLARED_SCOPE")
    graph = load(kit / "campaign/practice-registry-r043/PROGRAM-GRAPH.json")
    expected_projection = load(kit / "campaign/practice-registry-r043/PROGRAM-GRAPH-PROJECTION.json")
    projection = project_program_graph(validate_program_graph(graph), graph["graph_root"])
    case("CONTROL-PROGRAM-GRAPH", projection == expected_projection
         and projection["next_work_id"] is None)
    altered_graph = json.loads(json.dumps(graph)); altered_graph["nodes"] = altered_graph["nodes"][:-1]
    graph_refused = False
    try:
        validate_program_graph(altered_graph)
    except Refusal:
        graph_refused = True
    case("GRAPH-DENOMINATOR-SHRINK", graph_refused)
    mediated = (kit / "skill/ucm-pippi-mediated-agent/SKILL.md").read_text(encoding="utf-8")
    practice_reference = (
        kit / "skill/ucm-pippi-mediated-agent/references/constitutional-practice-registry.md"
    ).read_text(encoding="utf-8")
    machinery = (kit / "skill/ucm-workflow-crystallization/SKILL.md").read_text(encoding="utf-8")
    mediated_closure = (
        "references/constitutional-practice-registry.md" in mediated
        and all(term in practice_reference for term in (
            "agent_context", "Typed Review", "Program Graph", "boundary-scan",
            "UNKNOWN", "no network", "no telemetry",
        ))
    )
    machinery_closure = all(term in machinery for term in (
        "Pippi: machinery check.", "Constitutional Practice Registry",
        "Program Graph", "Typed Review", "Tool-response context",
    ))
    case("CONTROL-AGENT-SKILLS", mediated_closure and machinery_closure)
    tree = ast.parse((kit / "src/ucm/practice_registry.py").read_text(encoding="utf-8"))
    imports = {alias.name.split(".")[0] for node in ast.walk(tree)
               if isinstance(node, ast.Import) for alias in node.names}
    imports.update(node.module.split(".")[0] for node in ast.walk(tree)
                   if isinstance(node, ast.ImportFrom) and node.module)
    case("NETWORK-AND-TELEMETRY-ABSENT", not imports.intersection(
         {"http", "requests", "socket", "urllib", "telemetry"})
         and registry["network_policy"] == "NETWORK_FORBIDDEN"
         and registry["telemetry_policy"] == "DISABLED_BY_CONSTRUCTION")
    case("CONTROL-AUTHORITY-CEILING", all(row.get("authority_effect") == "NONE"
         and row.get("standing") == "INFORMATION_ONLY" and row.get("real_a5") is False
         and row.get("g0") == "CLOSED" for row in [registry, evaluation, graph, projection]))
    failed = sum(row["status"] == "FAIL" for row in cases)
    result_body = {"schema": "mosaic.ucm.practice-registry-r043-tier1-result.v0.1",
        "engineering_revision": "r043", "subject_root": subject,
        "qualification_root": qualification["root"],
        "operator_kit_root": manifest["manifest_root"], "builder_authored": True,
        "operator_executed": True, "cases": cases, "case_count": len(cases),
        "failed": failed, "status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR",
        **BOUNDARY}
    result = {**result_body, "court_root": sha(canonical(result_body))}
    path, evidence_sha = write_evidence(args.out_dir, result, cases)
    print(json.dumps({"status": result["status"], "cases": len(cases), "failed": failed,
        "court_root": result["court_root"], "evidence": str(path),
        "evidence_sha256": evidence_sha, **BOUNDARY}, sort_keys=True))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
