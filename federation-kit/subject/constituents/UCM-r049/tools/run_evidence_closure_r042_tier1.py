from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import unittest
import zipfile


BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FIXED = (1980, 1, 1, 0, 0, 0)


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def verify_kit(root_path: Path) -> dict:
    manifest = json.loads((root_path / "KIT-MANIFEST.json").read_text(encoding="utf-8"))
    body = {key: value for key, value in manifest.items() if key != "operator_kit_root"}
    if manifest.get("operator_kit_root") != sha(canonical(body)):
        raise ValueError("KIT_MANIFEST_ROOT_INVALID")
    expected = set()
    for row in manifest.get("members", []):
        relative = PurePosixPath(row["path"])
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise ValueError("KIT_MEMBER_PATH_REFUSED")
        if relative.as_posix() in expected:
            raise ValueError("KIT_MEMBER_DUPLICATE")
        expected.add(relative.as_posix())
        raw = root_path.joinpath(*relative.parts).read_bytes()
        if sha(raw) != row["sha256"] or len(raw) != row["bytes"]:
            raise ValueError("KIT_MEMBER_MISMATCH:" + row["path"])
    actual = {path.relative_to(root_path).as_posix() for path in root_path.rglob("*") if path.is_file()}
    if actual != expected | {"KIT-MANIFEST.json"} or len(expected) != manifest.get("member_count"):
        raise ValueError("KIT_MEMBER_SET_MISMATCH")
    return manifest


def parse_args(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--kit-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--controls-only", action="store_true")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv); kit = args.kit_root.resolve(); manifest = verify_kit(kit)
    if args.preflight_only:
        print(json.dumps({"status": "PASS", "adversarial_cases_executed": 0,
            "operator_kit_root": manifest["operator_kit_root"],
            "member_count": manifest["member_count"], "subject_imports": 0,
            **BOUNDARY}, sort_keys=True))
        return 0
    if args.out_dir is None and not args.controls_only:
        raise SystemExit("TIER1_OUT_DIR_REQUIRED")

    sys.path[:0] = [str(kit / "src"), str(kit / "tests"), str(kit / "tools")]
    from uclop.canonical import root
    from ucm.program_graph import validate_program_graph
    from ucm.review_evidence import build_review_evidence_catalog
    from ucm.typed_review import evaluate_typed_review

    cases = []
    def case(case_id: str, passed: bool, observed: str) -> None:
        cases.append({"case_id": case_id, "status": "PASS" if passed else "FAIL", "observed": observed})
        print(f"[case {len(cases):03d}] {case_id}: {cases[-1]['status']}", flush=True)
        print(f"[summary] completed={len(cases)} failed={sum(row['status']=='FAIL' for row in cases)}", flush=True)
    def refuses(case_id: str, code: str, function) -> None:
        try:
            function(); case(case_id, False, "NO_REFUSAL")
        except (ValueError, KeyError) as error:
            observed = getattr(error, "code", str(error).split("@", 1)[0])
            case(case_id, observed == code, observed if observed == code else
                 "UNEXPECTED_REFUSAL_SHA256:" + sha(str(error).encode("utf-8")))

    source = json.loads((kit / "release/SOURCE-MANIFEST.json").read_text(encoding="utf-8"))
    source_body = {key: value for key, value in source.items() if key != "root"}
    qualification = json.loads((kit / "release/UCM-v0.1-QUALIFICATION.json").read_text(encoding="utf-8"))
    qualification_body = {key: value for key, value in qualification.items() if key != "root"}
    program = json.loads((kit / "program/evidence-closure-r042/PROGRAM.json").read_text(encoding="utf-8"))
    catalog = json.loads((kit / "campaign/REVIEW-EVIDENCE-CATALOG.json").read_text(encoding="utf-8"))
    plan = json.loads((kit / "campaign/TYPED-REVIEW-PLAN-SUCCESSOR-001.json").read_text(encoding="utf-8"))
    pass_record = json.loads((kit / "campaign/TYPED-REVIEW-PASS-001.json").read_text(encoding="utf-8"))
    evaluation = json.loads((kit / "campaign/TYPED-REVIEW-EVALUATION-SUCCESSOR-001.json").read_text(encoding="utf-8"))
    graph = json.loads((kit / "campaign/PROGRAM-GRAPH-SUCCESSOR-001.json").read_text(encoding="utf-8"))

    source_ok = source.get("root") == sha(canonical(source_body)) == manifest["subject_root"]
    for row in source.get("members", []):
        path = kit / PurePosixPath(row["path"])
        source_ok = source_ok and path.is_file() and sha(path.read_bytes()) == row["sha256"] and path.stat().st_size == row["bytes"]
    case("CONTROL-EXACT-SUBJECT", source_ok, source.get("root", "MISSING"))
    case("CONTROL-QUALIFICATION-BINDING", qualification.get("root") == sha(canonical(qualification_body))
         and qualification.get("root") == manifest["qualification_root"]
         and qualification.get("source_manifest_root") == source["root"], qualification.get("status", "MISSING"))
    check_ids = program["direct_closure_check_ids"]
    case("CONTROL-ACCEPTANCE-DENOMINATOR", len(check_ids) == program["case_count"]
         and len(set(check_ids)) == len(check_ids)
         and all(check in qualification["test_ids"] for check in check_ids), str(len(check_ids)))
    suite = unittest.TestLoader().loadTestsFromNames(check_ids)
    stream = io.StringIO(); result = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
    case("CONTROL-R042-CLOSURE-TESTS", result.wasSuccessful() and result.testsRun == len(check_ids),
         f"{result.testsRun}/{len(check_ids)}")
    case("CONTROL-EVIDENCE-CATALOG", catalog["subject_root"] == source["root"]
         and catalog["source_roots"] == [qualification["root"]]
         and all(row["independence"] == "BUILDER" for row in catalog["entries"]), catalog["catalog_root"])
    rebuilt_evaluation = evaluate_typed_review(plan=plan, expected_plan_root=plan["review_plan_root"],
        passes=[pass_record], findings=[], evidence_catalog=catalog,
        expected_evidence_catalog_root=catalog["catalog_root"])
    case("CONTROL-TYPED-REVIEW", rebuilt_evaluation == evaluation
         and evaluation["saturation_status"] == "CONSTRUCTION_SATURATED_FOR_DECLARED_SCOPE",
         evaluation["saturation_status"])
    case("CONTROL-PROGRAM-GRAPH", validate_program_graph(graph) == graph
         and graph["instance_configuration"]["subject_root"] == source["root"], graph["graph_root"])
    predecessor = json.loads((kit / "program/evidence-closure-r042/PREDECESSOR-REVIEW-CUSTODY.json").read_text(encoding="utf-8"))
    custody_ok = predecessor["satisfies_r042_acceptance_case"] is False
    for row in predecessor["members"]:
        path = kit / PurePosixPath(row["path"])
        custody_ok = custody_ok and path.is_file() and sha(path.read_bytes()) == row["sha256"]
    case("CONTROL-R041-PREDECESSOR-CUSTODY", custody_ok, predecessor["review_custody_root"])

    if args.controls_only:
        failed = sum(row["status"] == "FAIL" for row in cases)
        print(json.dumps({"status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR",
            "control_cases_executed": len(cases), "adversarial_cases_executed": 0,
            "failed": failed, **BOUNDARY}, sort_keys=True))
        return 0 if failed == 0 else 3

    refuses("QUALIFICATION-ROOT-SWAP", "REVIEW_EVIDENCE_QUALIFICATION_ROOT_INVALID",
        lambda: build_review_evidence_catalog(subject_root=source["root"], sources=[{
            "source_kind": "PUBLIC_QUALIFICATION", "record": {**qualification, "root": "f" * 64}}]))
    refuses("QUALIFICATION-SUBJECT-SWAP", "REVIEW_EVIDENCE_SUBJECT_MISMATCH",
        lambda: build_review_evidence_catalog(subject_root="f" * 64, sources=[{
            "source_kind": "PUBLIC_QUALIFICATION", "record": qualification}]))
    refuses("INDEPENDENCE-LABEL-INJECTION", "UNKNOWN_FIELD",
        lambda: build_review_evidence_catalog(subject_root=source["root"], sources=[{
            "source_kind": "PUBLIC_QUALIFICATION", "independence": "INDEPENDENT", "record": qualification}]))
    bad_pass = deepcopy(pass_record); bad_pass["observations"][0]["evidence_roots"] = ["f" * 64]
    refuses("REVIEW-EVIDENCE-ROOT-SWAP", "REVIEW_EVIDENCE_ROOT_UNRESOLVED",
        lambda: evaluate_typed_review(plan=plan, expected_plan_root=plan["review_plan_root"],
            passes=[bad_pass], findings=[], evidence_catalog=catalog,
            expected_evidence_catalog_root=catalog["catalog_root"]))
    bad_graph = deepcopy(graph)
    closed = next(row for row in bad_graph["nodes"] if row["kind"] == "ACCEPTANCE_CASE")
    closed["evidence_roots"] = ["f" * 64]
    bad_graph["graph_root"] = root({key: value for key, value in bad_graph.items() if key != "graph_root"})
    refuses("GRAPH-EVIDENCE-ROOT-SWAP", "REVIEW_EVIDENCE_ROOT_UNRESOLVED",
            lambda: validate_program_graph(bad_graph))
    narrowed = deepcopy(program); narrowed["direct_closure_check_ids"] = narrowed["direct_closure_check_ids"][:-1]
    case("ACCEPTANCE-DENOMINATOR-SHRINK", len(narrowed["direct_closure_check_ids"]) != narrowed["case_count"],
         "SHRINK_DETECTED")
    authority_ok = all(record.get("standing") == "INFORMATION_ONLY"
        and record.get("authority_effect") == "NONE" and record.get("real_a5") is False
        and record.get("g0") == "CLOSED" for record in (qualification, program, catalog, plan, evaluation, graph))
    case("CONTROL-AUTHORITY-CEILING", authority_ok, "NONE")

    failed = sum(row["status"] == "FAIL" for row in cases)
    result_body = {"schema": "mosaic.ucm.evidence-closure-r042-tier1-result.v0.1",
        "operator_kit_root": manifest["operator_kit_root"], "subject_root": source["root"],
        "qualification_root": qualification["root"], "program_root": program["program_root"],
        "builder_authored": True, "operator_executed": True,
        "cases": cases, "case_count": len(cases), "failed": failed,
        "status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR", **BOUNDARY}
    result = {**result_body, "court_root": sha(canonical(result_body))}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    evidence = args.out_dir / f"UCM-r042-EVIDENCE-CLOSURE-TIER1-EVIDENCE-{result['court_root'][:16]}.zip"
    report = ("# UCM r042 evidence-closure Tier 1 evidence\n\n"
              f"Status: `{result['status']}`\n\nBuilder-authored, operator-executed; grants no authority.\n").encode("utf-8")
    members = [("REPORT.md", report), ("RUN-TIER1.py", Path(__file__).read_bytes()),
               ("TIER1-RESULT.json", canonical(result) + b"\n")]
    with zipfile.ZipFile(evidence, "w", compression=zipfile.ZIP_STORED) as package:
        for name, raw in members:
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_STORED
            package.writestr(info, raw)
    print(json.dumps({"status": result["status"], "cases": len(cases), "failed": failed,
        "court_root": result["court_root"], "subject_root": source["root"],
        "qualification_root": qualification["root"], "evidence": str(evidence),
        "evidence_sha256": sha(evidence.read_bytes()), **BOUNDARY}, sort_keys=True))
    return 0 if failed == 0 else 3


if __name__ == "__main__":
    raise SystemExit(main())
