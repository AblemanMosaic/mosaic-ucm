#!/usr/bin/env python3
"""Builder-authored, operator-runnable r045 focused-review Tier 1 court."""
from __future__ import annotations

import argparse
from copy import deepcopy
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
    return json.loads(path.read_text(encoding="utf-8"))


def verify_kit_stdlib(kit):
    manifest = load(kit / "KIT-MANIFEST.json")
    body = {key: value for key, value in manifest.items() if key != "manifest_root"}
    if manifest.get("manifest_root") != sha(canonical(body)):
        raise ValueError("KIT_MANIFEST_ROOT_INVALID")
    members = manifest.get("members")
    if type(members) is not list or manifest.get("member_count") != len(members):
        raise ValueError("KIT_MEMBER_DENOMINATOR_INVALID")
    expected = set()
    for row in members:
        name = PurePosixPath(row["path"])
        if name.is_absolute() or ".." in name.parts or name.as_posix() in expected:
            raise ValueError("KIT_MEMBER_PATH_INVALID")
        expected.add(name.as_posix()); path = kit.joinpath(*name.parts)
        if not path.is_file():
            raise ValueError("KIT_MEMBER_MISSING")
        raw = path.read_bytes()
        if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
            raise ValueError("KIT_MEMBER_HASH_MISMATCH")
    observed = {path.relative_to(kit).as_posix() for path in kit.rglob("*") if path.is_file()}
    if observed != expected | {"KIT-MANIFEST.json"}:
        raise ValueError("KIT_MEMBER_SET_MISMATCH")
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


def main(argv=None):
    args = parse_args(argv); kit = args.kit_root.resolve()
    manifest = verify_kit_stdlib(kit)
    if args.preflight_only:
        print(json.dumps({"status": "PASS", "operator_kit_root": manifest["manifest_root"],
            "member_count": manifest["member_count"], "subject_imports": 0,
            "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
        return 0
    sys.path.insert(0, str(kit / "src"))
    from uclop.canonical import Refusal, root
    from ucm.focused_qualification import (
        build_focused_diagnostics, build_focused_qualification,
        validate_focused_diagnostics, validate_focused_qualification,
        verify_focused_denominator)
    from ucm.operator_controls import (
        build_operator_case_result, require_exact_refusal,
        validate_operator_case_result, verify_closed_tree,
        verify_no_python_bytecode_residue)
    from ucm.practice_registry import build_practice_registry
    from ucm.program_graph import project_program_graph
    from ucm.review_evidence import build_review_evidence_catalog
    from ucm.review_anchors import validate_review_closure_anchors
    from ucm.review_verdicts import validate_review_verdict_axes, build_review_verdict_axes

    program_dir = kit / "program/focused-review-closure-r045"
    campaign_dir = kit / "campaign/focused-review-closure-r045"
    evidence_dir = kit / "evidence/focused-review-closure-r045"
    subject = load(program_dir / "SUBJECT-DENOMINATOR.json")
    dependency = load(program_dir / "DEPENDENCY-DENOMINATOR.json")
    qualification = load(evidence_dir / "FOCUSED-QUALIFICATION.json")
    diagnostics = load(evidence_dir / "FOCUSED-DIAGNOSTICS.json")
    graph = load(campaign_dir / "PROGRAM-GRAPH.json")
    anchors = load(campaign_dir / "EXTERNAL-ANCHORS.json")
    verdict = load(campaign_dir / "REVIEW-VERDICT-AXES.json")
    cases = []

    def case(case_id, passed, evidence_root, expected_code=None, observed_code=None):
        record = build_operator_case_result(
            case_id=case_id, status="PASS" if passed else "FAIL",
            expected_code=expected_code, observed_code=observed_code,
            evidence_root=evidence_root)
        validate_operator_case_result(record); cases.append(record)
        print(f"[case {len(cases):03d}] {case_id}: {record['status']}", flush=True)
        print(f"[summary] completed={len(cases)} failed={sum(row['status'] != 'PASS' for row in cases)}",
              flush=True)

    custody = verify_closed_tree(tree_root=kit, manifest=manifest)
    case("CONTROL-KIT-CUSTODY", True, custody["control_root"])
    bytecode = verify_no_python_bytecode_residue(tree_root=kit)
    case("CONTROL-BYTECODE-FREE", True, bytecode["control_root"])
    subject_control = verify_focused_denominator(
        tree_root=kit, record=subject, root_field="subject_denominator_root",
        expected_root=manifest["subject_root"], required_paths=[])
    dependency_control = verify_focused_denominator(
        tree_root=kit, record=dependency, root_field="dependency_denominator_root",
        expected_root=manifest["dependency_denominator_root"],
        required_paths=dependency["required_runner_paths"])
    case("CONTROL-DENOMINATORS", True, root({"subject": subject_control,
                                             "dependency": dependency_control}))
    validate_focused_qualification(
        qualification, expected_qualification_root=manifest["qualification_root"],
        expected_subject_root=manifest["subject_root"],
        expected_dependency_root=manifest["dependency_denominator_root"])
    validate_focused_diagnostics(
        diagnostics, expected_diagnostic_root=manifest["diagnostic_root"],
        expected_qualification_root=manifest["qualification_root"])
    case("CONTROL-QUALIFICATION", True, qualification["qualification_root"])
    anchors = validate_review_closure_anchors(
        anchors, expected_anchor_root=manifest["anchor_root"])
    projection = project_program_graph(
        graph, anchors["program_graph_root"],
        expected_review_evidence_catalog_root=anchors["evidence_catalog_root"],
        expected_subject_root=anchors["subject_root"])
    case("CONTROL-EXTERNAL-ANCHORS",
         projection["anchor_status"] == "EXTERNAL_ANCHORED",
         projection["projection_root"])
    validate_review_verdict_axes(
        verdict, expected_verdict_root=manifest["verdict_root"],
        expected_focused_subject_root=manifest["subject_root"])
    case("CONTROL-VERDICT-AXES", True, verdict["verdict_root"])
    registry = build_practice_registry()
    case("CONTROL-PRACTICE-REGISTRY",
         "SEMANTIC_RECEIPT_DETERMINISM" in
         {row["practice_id"] for row in registry["practices"]},
         registry["registry_root"])

    shrunk_body = {key: deepcopy(value) for key, value in dependency.items()
                   if key != "dependency_denominator_root"}
    shrunk_body["members"] = shrunk_body["members"][:-1]
    shrunk_body["member_count"] -= 1
    shrunk = {**shrunk_body, "dependency_denominator_root": root(shrunk_body)}
    refusal = require_exact_refusal(lambda: verify_focused_denominator(
        tree_root=kit, record=shrunk, root_field="dependency_denominator_root",
        expected_root=manifest["dependency_denominator_root"],
        required_paths=dependency["required_runner_paths"]),
        expected_code="FOCUSED_DENOMINATOR_EXPECTED_ROOT_MISMATCH")
    case("DENOMINATOR-RESEALED-SHRINK", True, refusal["control_root"],
         refusal["expected_code"], refusal["observed_code"])
    refusal = require_exact_refusal(lambda: project_program_graph(
        graph, graph["graph_root"], expected_subject_root=anchors["subject_root"]),
        expected_code="PROGRAM_GRAPH_PARTIAL_ANCHOR_SET")
    case("PARTIAL-ANCHOR-SET", True, refusal["control_root"],
         refusal["expected_code"], refusal["observed_code"])
    refusal = require_exact_refusal(lambda: project_program_graph(
        graph, root("wrong-graph"),
        expected_review_evidence_catalog_root=anchors["evidence_catalog_root"],
        expected_subject_root=anchors["subject_root"]),
        expected_code="PROGRAM_GRAPH_EXPECTED_ROOT_MISMATCH")
    case("EXTERNAL-GRAPH-ANCHOR-SWAP", True, refusal["control_root"],
         refusal["expected_code"], refusal["observed_code"])
    swapped_anchors = deepcopy(anchors)
    swapped_anchors["program_graph_root"] = root("swapped-graph")
    swapped_anchor_body = {key: value for key, value in swapped_anchors.items()
                           if key != "anchor_root"}
    swapped_anchors["anchor_root"] = root(swapped_anchor_body)
    refusal = require_exact_refusal(lambda: validate_review_closure_anchors(
        swapped_anchors, expected_anchor_root=manifest["anchor_root"]),
        expected_code="REVIEW_ANCHOR_SET_INVALID")
    case("COMPOUND-ANCHOR-SET-SWAP", True, refusal["control_root"],
         refusal["expected_code"], refusal["observed_code"])
    bad_receipt = deepcopy(qualification)
    bad_receipt["full_release_qualification"] = True
    bad_body = {key: value for key, value in bad_receipt.items()
                if key != "qualification_root"}
    bad_receipt["qualification_root"] = root(bad_body)
    refusal = require_exact_refusal(lambda: build_review_evidence_catalog(
        subject_root=manifest["subject_root"],
        sources=[{"source_kind": "FOCUSED_QUALIFICATION", "record": bad_receipt}]),
        expected_code="REVIEW_EVIDENCE_CHECK_DENOMINATOR_INVALID")
    case("FOCUSED-AS-RELEASE-LAUNDERING", True, refusal["control_root"],
         refusal["expected_code"], refusal["observed_code"])
    semantic_a = build_focused_qualification(
        version=qualification["version"], engineering_revision="r045",
        subject_denominator_root=manifest["subject_root"],
        dependency_denominator_root=manifest["dependency_denominator_root"],
        test_outcomes=qualification["test_outcomes"],
        generator_checks=qualification["generator_checks"])
    observation = {"observation_id": "timing-probe", "exit_code": 0,
                   "stdout_sha256": root("stdout"), "stderr_sha256": root("stderr")}
    diag_a = build_focused_diagnostics(
        qualification_root=semantic_a["qualification_root"],
        observations=[{**observation, "elapsed_ms": 1}])
    diag_b = build_focused_diagnostics(
        qualification_root=semantic_a["qualification_root"],
        observations=[{**observation, "elapsed_ms": 999}])
    case("TIMING-VARIATION-SAME-SEMANTIC-ROOT",
         semantic_a["qualification_root"] == qualification["qualification_root"]
         and diag_a["diagnostic_root"] != diag_b["diagnostic_root"],
         root({"qualification": semantic_a["qualification_root"],
               "diagnostic_a": diag_a["diagnostic_root"],
               "diagnostic_b": diag_b["diagnostic_root"]}))
    refusal = require_exact_refusal(lambda: build_review_verdict_axes(
        focused_subject_root=manifest["subject_root"], focused_outcome="PASS",
        focused_evidence_roots=[], full_release_root=root("release"),
        full_release_outcome="NOT_IN_DENOMINATOR", full_release_evidence_roots=[]),
        expected_code="REVIEW_RELEASE_DENOMINATOR_CONTRADICTION")
    case("VERDICT-AXIS-LAUNDERING", True, refusal["control_root"],
         refusal["expected_code"], refusal["observed_code"])
    refusal = require_exact_refusal(lambda: build_operator_case_result(
        case_id="WRONG-CODE", status="PASS", expected_code="EXPECTED",
        observed_code="WRONG", evidence_root=root("case")),
        expected_code="OPERATOR_CASE_REFUSAL_CODE_MISMATCH")
    case("CASE-REFUSAL-CODE-LAUNDERING", True, refusal["control_root"],
         refusal["expected_code"], refusal["observed_code"])
    case("CONTROL-AUTHORITY-CEILING", all(row["authority_effect"] == "NONE"
         and row["real_a5"] is False and row["g0"] == "CLOSED" for row in cases),
         manifest["manifest_root"])

    failed = sum(row["status"] != "PASS" for row in cases)
    result_body = {"schema": "mosaic.ucm.focused-review-r045-tier1-result.v0.1",
        "subject_root": manifest["subject_root"],
        "qualification_root": manifest["qualification_root"],
        "operator_kit_root": manifest["manifest_root"],
        "builder_authored": True, "operator_executed": True,
        "cases": cases, "case_count": len(cases), "failed": failed,
        "status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR", **BOUNDARY}
    result = {**result_body, "court_root": root(result_body)}
    payload = canonical(result) + b"\n"
    evidence_manifest_body = {"schema": "mosaic.ucm.focused-review-r045-tier1-evidence.v0.1",
        "court_root": result["court_root"],
        "members": [{"path": "TIER1-RESULT.json", "sha256": sha(payload),
                     "bytes": len(payload)}], "member_count": 1, **BOUNDARY}
    evidence_manifest = {**evidence_manifest_body,
                         "manifest_root": root(evidence_manifest_body)}
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as package:
        for name, raw in (("EVIDENCE-MANIFEST.json", canonical(evidence_manifest) + b"\n"),
                          ("TIER1-RESULT.json", payload)):
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED; info.external_attr = 0o100644 << 16
            package.writestr(info, raw)
    out = args.out_dir.resolve(); out.mkdir(parents=True, exist_ok=True)
    evidence = out / ("UCM-r045-FOCUSED-REVIEW-TIER1-EVIDENCE-"
                      + result["court_root"][:16] + ".zip")
    evidence.write_bytes(archive.getvalue())
    print(json.dumps({"status": result["status"], "cases": len(cases),
        "failed": failed, "court_root": result["court_root"],
        "evidence": str(evidence), "evidence_sha256": sha(archive.getvalue()),
        **BOUNDARY}, sort_keys=True))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
