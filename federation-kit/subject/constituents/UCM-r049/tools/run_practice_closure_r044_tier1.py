#!/usr/bin/env python3
"""Builder-authored, operator-runnable r044 closure court."""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

# Exact operator envelopes must not be mutated merely by importing the subject.
sys.dont_write_bytecode = True


BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FIXED = (1980, 1, 1, 0, 0, 0)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_kit(root_path):
    root_path = Path(root_path).resolve(); manifest = load(root_path / "KIT-MANIFEST.json")
    body = {key: value for key, value in manifest.items() if key != "manifest_root"}
    if sha(canonical(body)) != manifest.get("manifest_root"):
        raise ValueError("KIT_MANIFEST_ROOT_INVALID")
    members = manifest.get("members")
    if not isinstance(members, list) or manifest.get("member_count") != len(members):
        raise ValueError("KIT_MEMBER_DENOMINATOR_INVALID")
    expected = set(); total = 0
    for row in members:
        if set(row) != {"path", "sha256", "bytes"}:
            raise ValueError("KIT_MEMBER_ROW_INVALID")
        path = PurePosixPath(row["path"])
        if path.is_absolute() or ".." in path.parts or path.as_posix() in expected:
            raise ValueError("KIT_MEMBER_PATH_INVALID")
        expected.add(path.as_posix()); raw = root_path.joinpath(*path.parts).read_bytes(); total += len(raw)
        if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
            raise ValueError("KIT_MEMBER_HASH_MISMATCH:" + path.as_posix())
    observed = {path.relative_to(root_path).as_posix() for path in root_path.rglob("*")
                if path.is_file() and not path.is_symlink()}
    if observed != expected | {"KIT-MANIFEST.json"}:
        raise ValueError("KIT_MEMBER_SET_MISMATCH")
    return {"status": "PASS", "manifest": manifest, "member_count": len(expected),
            "total_bytes": total, "subject_imports": 0}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit-root", required=True, type=Path)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args(argv)
    if not args.preflight_only and args.out_dir is None:
        parser.error("--out-dir is required unless --preflight-only is used")
    return args


def write_evidence(out_dir, result, cases):
    rows = {"TIER1-RESULT.json": canonical(result) + b"\n",
            "CASES.json": canonical({"cases": cases}) + b"\n"}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as package:
        for name, raw in sorted(rows.items()):
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED; info.external_attr = 0o100644 << 16
            package.writestr(info, raw)
    raw = buffer.getvalue(); out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / ("UCM-r044-PRACTICE-CLOSURE-TIER1-EVIDENCE-" + result["court_root"][:16] + ".zip")
    path.write_bytes(raw); return path, sha(raw)


def main(argv=None):
    args = parse_args(argv); custody = verify_kit(args.kit_root); manifest = custody["manifest"]
    if args.preflight_only:
        print(json.dumps({"status": "PASS", "operator_kit_root": manifest["manifest_root"],
            "member_count": custody["member_count"], "subject_imports": custody["subject_imports"],
            "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True)); return 0
    kit = args.kit_root.resolve(); sys.path.insert(0, str(kit / "src"))
    from uclop.canonical import Refusal, root
    from ucm.operator_controls import (require_exact_refusal,
                                       verify_closed_tree,
                                       verify_no_python_bytecode_residue)
    from ucm.practice_registry import build_practice_registry
    from ucm.program_graph import project_program_graph
    from ucm.projection_status import validate_program_status
    from ucm.review_anchors import validate_review_closure_anchors
    from ucm.review_evidence import rederive_review_evidence_catalog
    from ucm.typed_review import evaluate_typed_review, validate_typed_review_plan

    cases = []
    def case(case_id, condition):
        cases.append({"case_id": case_id, "status": "PASS" if condition else "FAIL"})
        print(f"[case {len(cases):03d}] {case_id}: {cases[-1]['status']}", flush=True)
        print(f"[summary] completed={len(cases)} failed={sum(r['status']=='FAIL' for r in cases)}", flush=True)

    product_custody = verify_closed_tree(tree_root=kit, manifest=manifest)
    case("CONTROL-KIT-CUSTODY", custody["status"] == "PASS"
         and product_custody["status"] == "PASS"
         and product_custody["manifest_root"] == manifest["manifest_root"])
    bytecode_control = verify_no_python_bytecode_residue(tree_root=kit)
    case("CONTROL-BYTECODE-FREE-ENVELOPE",
         sys.dont_write_bytecode is True
         and bytecode_control["status"] == "PASS"
         and bytecode_control["residue_count"] == 0)
    qualification = load(kit / "evidence/practice-closure-r044/FOCUSED-QUALIFICATION.json")
    qbody = {key: value for key, value in qualification.items() if key != "qualification_root"}
    case("CONTROL-FOCUSED-QUALIFICATION", qualification.get("schema") == "mosaic.ucm.focused-qualification.v0.1"
         and qualification.get("full_release_qualification") is False
         and qualification.get("status") == "PASS"
         and qualification.get("qualification_root") == sha(canonical(qbody))
         and qualification.get("qualification_root") == manifest["qualification_root"]
         and qualification.get("subject_denominator_root") == manifest["subject_root"])
    anchors = load(kit / "campaign/practice-closure-r044/EXTERNAL-ANCHORS.json")
    case("CONTROL-EXTERNAL-ANCHORS", validate_review_closure_anchors(
        anchors, expected_anchor_root=manifest["anchor_root"]) == anchors
        and all(anchors[field] == manifest[field] for field in (
            "subject_root", "qualification_root", "evidence_catalog_root",
            "review_plan_root", "program_graph_root", "program_status_root")))
    sources = load(kit / "campaign/practice-closure-r044/REVIEW-EVIDENCE-SOURCES.json")["sources"]
    catalog = load(kit / "campaign/practice-closure-r044/REVIEW-EVIDENCE-CATALOG.json")
    derived = rederive_review_evidence_catalog(
        catalog=catalog, sources=sources,
        expected_catalog_root=manifest["evidence_catalog_root"],
        expected_subject_root=manifest["subject_root"])
    case("CONTROL-EVIDENCE-REDERIVATION", derived == catalog)
    plan = load(kit / "campaign/practice-closure-r044/TYPED-REVIEW-PLAN.json")
    passes = load(kit / "campaign/practice-closure-r044/TYPED-REVIEW-PASSES.json")["passes"]
    expected_evaluation = load(kit / "campaign/practice-closure-r044/TYPED-REVIEW-EVALUATION.json")
    evaluation = evaluate_typed_review(
        plan=validate_typed_review_plan(plan), expected_plan_root=manifest["review_plan_root"],
        passes=passes, findings=[], evidence_catalog=catalog, evidence_sources=sources,
        expected_evidence_catalog_root=manifest["evidence_catalog_root"])
    case("CONTROL-TYPED-REVIEW", evaluation == expected_evaluation
         and evaluation["saturation_status"] == "CONSTRUCTION_SATURATED_FOR_DECLARED_SCOPE")
    graph = load(kit / "campaign/practice-closure-r044/PROGRAM-GRAPH.json")
    expected_projection = load(kit / "campaign/practice-closure-r044/PROGRAM-GRAPH-PROJECTION.json")
    projection = project_program_graph(
        graph, manifest["program_graph_root"],
        expected_review_evidence_catalog_root=manifest["evidence_catalog_root"],
        expected_subject_root=manifest["subject_root"])
    case("CONTROL-PROGRAM-GRAPH", projection == expected_projection
         and projection["next_work_id"] == "work.operator")
    status = load(kit / "campaign/practice-closure-r044/PROGRAM-STATUS.json")
    valid_status = validate_program_status(
        status, expected_status_root=manifest["program_status_root"],
        expected_program_root=manifest["program_root"],
        expected_subject_root=manifest["subject_root"])
    case("CONTROL-PROJECTION-STATUS", valid_status["axes"]["overall_goal"] == "ACTIVE"
         and valid_status["axes"]["operator_tier1"] == "NOT_RUN"
         and valid_status["next_boundary"] == "USER_RUN_OPERATOR_TIER1")
    swapped_sources = deepcopy(sources)
    swapped_record = swapped_sources[0]["record"]
    swapped_record["test_ids"] = sorted(set(swapped_record["test_ids"] + ["forged.check"]))
    swapped_record["test_count"] = len(swapped_record["test_ids"])
    swapped_record["qualification_root"] = root({key: value for key, value in swapped_record.items()
                                                   if key != "qualification_root"})
    refusal = require_exact_refusal(
        lambda: rederive_review_evidence_catalog(
            catalog=catalog, sources=swapped_sources,
            expected_catalog_root=manifest["evidence_catalog_root"],
            expected_subject_root=manifest["subject_root"]),
        expected_code="REVIEW_EVIDENCE_DERIVED_ROOT_MISMATCH")
    case("SOURCE-RECEIPT-SWAP-REFUSED", refusal["observed_code"] == "REVIEW_EVIDENCE_DERIVED_ROOT_MISMATCH")
    graph_refusal = require_exact_refusal(
        lambda: project_program_graph(
            graph, root("wrong-graph"),
            expected_review_evidence_catalog_root=manifest["evidence_catalog_root"],
            expected_subject_root=manifest["subject_root"]),
        expected_code="PROGRAM_GRAPH_EXPECTED_ROOT_MISMATCH")
    case("GRAPH-EXPECTED-ROOT-SWAP", graph_refusal["status"] == "PASS")
    registry = build_practice_registry()
    practice = next(row for row in registry["practices"]
                    if row["practice_id"] == "PROJECTION_STATUS_COHERENCE")
    case("CONTROL-PROJECTION-STATUS-PRACTICE",
         practice["instance_configuration"]["historical_finding_ids"] == ["R42-02", "R43-04"]
         and "STATUS_AXES_EXPLICIT" in practice["cm1"]["invariant_ids"])
    mediated = (kit / "skill/ucm-pippi-mediated-agent/SKILL.md").read_text(encoding="utf-8")
    references = [
        "references/constitutional-practice-registry.md",
        "references/program-graph-and-typed-review.md",
    ]
    skill_ok = all(name in mediated and (kit / "skill/ucm-pippi-mediated-agent" / name).is_file()
                   for name in references)
    case("CONTROL-SKILL-DOCUMENT-CONFORMANCE", skill_ok)
    case("CONTROL-AUTHORITY-CEILING", all(row.get("authority_effect") == "NONE"
         and row.get("standing") == "INFORMATION_ONLY" and row.get("real_a5") is False
         and row.get("g0") == "CLOSED" for row in
         [qualification, anchors, catalog, evaluation, graph, projection, status, registry]))
    failed = sum(row["status"] == "FAIL" for row in cases)
    result_body = {"schema": "mosaic.ucm.practice-closure-r044-tier1-result.v0.1",
        "engineering_revision": "r044", "subject_root": manifest["subject_root"],
        "qualification_root": manifest["qualification_root"],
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
