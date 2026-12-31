from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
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
    manifest_path = root_path / "KIT-MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    body = {key: value for key, value in manifest.items() if key != "operator_kit_root"}
    if manifest.get("operator_kit_root") != sha(canonical(body)):
        raise ValueError("KIT_MANIFEST_ROOT_INVALID")
    expected: set[str] = set()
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
    actual = {path.relative_to(root_path).as_posix() for path in root_path.rglob("*")
              if path.is_file()}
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
    args = parse_args(argv)
    kit = args.kit_root.resolve()
    manifest = verify_kit(kit)
    if args.preflight_only:
        print(json.dumps({"status": "PASS", "adversarial_cases_executed": 0,
            "operator_kit_root": manifest["operator_kit_root"],
            "member_count": manifest["member_count"], "subject_imports": 0,
            **BOUNDARY}, sort_keys=True))
        return 0

    if args.out_dir is None and not args.controls_only:
        raise SystemExit("TIER1_OUT_DIR_REQUIRED")

    sys.path.insert(0, str(kit / "src"))
    from uclop.canonical import root
    from ucm.program_graph import project_program_graph, validate_program_graph
    from ucm.typed_review import build_typed_review_plan, evaluate_typed_review, validate_typed_review_plan
    from ucm.pippi_tool_context import validate_tool_response_context

    cases: list[dict] = []

    def case(case_id: str, passed: bool, observed: str) -> None:
        cases.append({"case_id": case_id, "status": "PASS" if passed else "FAIL",
                      "observed": observed})
        print(f"[case {len(cases):03d}] {case_id}: {cases[-1]['status']}", flush=True)
        print(f"[summary] completed={len(cases)} failed={sum(x['status']=='FAIL' for x in cases)}", flush=True)

    def refuses(case_id: str, code: str, function) -> None:
        try:
            function()
            case(case_id, False, "NO_REFUSAL")
        except ValueError as error:
            observed = getattr(error, "code", str(error).split("@", 1)[0])
            case(case_id, observed == code, observed if observed == code else
                 "UNEXPECTED_REFUSAL_SHA256:" + sha(str(error).encode("utf-8")))

    graph = json.loads((kit / "examples/program-review-r041/PROGRAM-GRAPH.json").read_text(encoding="utf-8"))
    projection = json.loads((kit / "examples/program-review-r041/PROGRAM-GRAPH-PROJECTION.json").read_text(encoding="utf-8"))
    r039_plan = json.loads((kit / "examples/program-review-r041/R039-TYPED-REVIEW-PLAN.json").read_text(encoding="utf-8"))
    r040_plan = json.loads((kit / "examples/program-review-r041/R040-TYPED-REVIEW-PLAN.json").read_text(encoding="utf-8"))
    r039_eval = json.loads((kit / "examples/program-review-r041/R039-TYPED-REVIEW-EVALUATION.json").read_text(encoding="utf-8"))
    r040_eval = json.loads((kit / "examples/program-review-r041/R040-TYPED-REVIEW-EVALUATION.json").read_text(encoding="utf-8"))
    demo = json.loads((kit / "examples/program-review-r041/DEMONSTRATION.json").read_text(encoding="utf-8"))
    receipt = json.loads((kit / "qualification/POSITIVE-QUALIFICATION.json").read_text(encoding="utf-8"))
    program = json.loads((kit / "program/program-review-r041/PROGRAM.json").read_text(encoding="utf-8"))

    case("CONTROL-KIT-CUSTODY", manifest["member_count"] == len(manifest["members"]), "CLOSED")
    case("CONTROL-QUALIFICATION", receipt["status"] == "PASS"
         and receipt["program_root"] == program["program_root"], receipt["status"])
    case("CONTROL-PROGRAM", program["engineering_revision"] == "r041"
         and program["case_count"] >= 18, str(program["case_count"]))
    case("CONTROL-GRAPH", validate_program_graph(graph)["graph_root"] == graph["graph_root"], graph["graph_root"])
    case("CONTROL-REVIEW-PLANS", all(validate_typed_review_plan(row)["review_plan_root"] == row["review_plan_root"]
         for row in (r039_plan, r040_plan)), "2")
    case("CONTROL-DEMONSTRATION", demo["r039"]["saturation_status"] == "CONTINUE"
         and demo["r040"]["saturation_status"] == "CONTINUE", "CONTINUE/CONTINUE")
    case("CONTROL-TOOL-RESPONSE-CONTEXT", validate_tool_response_context(projection["agent_context"])["response_context_root"]
         == projection["agent_context"]["response_context_root"], "ROOTED")
    case("CONTROL-CLI-ABI-PARITY", receipt["cli_abi_status"] == "PASS", receipt["cli_abi_status"])

    if args.controls_only:
        failed = sum(row["status"] == "FAIL" for row in cases)
        print(json.dumps({"status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR",
            "control_cases_executed": len(cases), "adversarial_cases_executed": 0,
            "failed": failed, **BOUNDARY}, sort_keys=True))
        return 0 if failed == 0 else 3

    altered = deepcopy(graph)
    removed_node_id = altered["nodes"][-1]["node_id"]
    altered["nodes"] = altered["nodes"][:-1]
    altered["edges"] = [row for row in altered["edges"]
                        if removed_node_id not in {row["source_id"], row["target_id"]}]
    altered["graph_root"] = root({key: value for key, value in altered.items() if key != "graph_root"})
    refuses("GRAPH-DENOMINATOR-SHRINK", "PROGRAM_GRAPH_EXPECTED_ROOT_MISMATCH",
            lambda: project_program_graph(graph=altered, expected_graph_root=graph["graph_root"]))
    swapped = deepcopy(graph); swapped["graph_root"] = "f" * 64
    refuses("GRAPH-ROOT-SWAP", "PROGRAM_GRAPH_INVALID", lambda: validate_program_graph(swapped))
    closed = deepcopy(graph)
    target = next(row for row in closed["nodes"] if row["kind"] == "ACCEPTANCE_CASE")
    target["status"] = "CLOSED"
    target["evidence_roots"] = []
    closed["graph_root"] = root({key: value for key, value in closed.items() if key != "graph_root"})
    refuses("GRAPH-ACCEPTANCE-EVIDENCE-DELETED", "PROGRAM_GRAPH_ACCEPTANCE_CLOSURE_UNPROVEN",
            lambda: validate_program_graph(closed))

    resealed_plan = deepcopy(r040_plan)
    removed_lane = resealed_plan["lanes"].pop()
    removed_lane_id = removed_lane["lane_id"]
    removed_obligation_ids = {row["obligation_id"] for row in removed_lane["obligations"]}
    resealed_plan["cm1"]["required_lane_ids"] = [row for row in resealed_plan["cm1"]["required_lane_ids"]
                                                     if row != removed_lane_id]
    resealed_plan["cm1"]["required_obligation_ids"] = [row for row in resealed_plan["cm1"]["required_obligation_ids"]
                                                           if row not in removed_obligation_ids]
    resealed_plan["cm2"]["lane_order"] = [row for row in resealed_plan["cm2"]["lane_order"]
                                             if row != removed_lane_id]
    resealed_plan = build_typed_review_plan(**{key: resealed_plan[key] for key in (
        "review_id", "specification", "cm1", "cm2", "instance_configuration",
        "predecessor_review_root", "lanes")})
    refuses("REVIEW-PLAN-DENOMINATOR-SHRINK", "TYPED_REVIEW_EXPECTED_PLAN_ROOT_MISMATCH",
            lambda: evaluate_typed_review(plan=resealed_plan, expected_plan_root=r040_plan["review_plan_root"], passes=[], findings=[]))
    swapped_plan = deepcopy(r040_plan); swapped_plan["review_plan_root"] = "f" * 64
    refuses("REVIEW-PLAN-ROOT-SWAP", "TYPED_REVIEW_PLAN_INVALID", lambda: validate_typed_review_plan(swapped_plan))
    case("REVIEW-OPEN-FINDING-NOT-SATURATED", r039_eval["saturation_status"] == "CONTINUE"
         and r040_eval["saturation_status"] == "CONTINUE", r040_eval["saturation_status"])

    bad_context = deepcopy(projection["agent_context"])
    bad_context["context_lines"] = bad_context["context_lines"][:-1]
    bad_context["response_context_root"] = root({key: value for key, value in bad_context.items()
                                                  if key != "response_context_root"})
    refuses("RESPONSE-CONTEXT-RESEALED-NARROWING", "PIPPI_RESPONSE_CONTEXT_EXPECTED_ROOT_MISMATCH",
            lambda: validate_tool_response_context(bad_context,
                expected_response_context_root=projection["agent_context"]["response_context_root"]))
    review_pin = manifest["carried_review_root"]
    carried = b"".join((kit / path).read_bytes() for path in manifest["carried_review_paths"])
    case("CONTROL-CARRIED-REVIEWS", sha(carried) == review_pin, sha(carried))
    authority_ok = all(record.get("authority_effect") == "NONE" and record.get("standing") == "INFORMATION_ONLY"
                       and record.get("real_a5") is False and record.get("g0") == "CLOSED"
                       for record in (graph, projection, r039_plan, r040_plan, r039_eval, r040_eval, demo))
    case("CONTROL-AUTHORITY-CEILING", authority_ok, "NONE")

    failed = sum(row["status"] == "FAIL" for row in cases)
    result_body = {"schema": "mosaic.ucm.program-review-r041-tier1-result.v0.1",
        "operator_kit_root": manifest["operator_kit_root"], "cases": cases,
        "case_count": len(cases), "failed": failed,
        "status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR", **BOUNDARY}
    result = {**result_body, "court_root": sha(canonical(result_body))}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    evidence = args.out_dir / f"UCM-r041-PROGRAM-REVIEW-TIER1-EVIDENCE-{result['court_root'][:16]}.zip"
    members = [("REPORT.md", ("# UCM r041 Program Graph and Typed Review Tier 1 evidence\n\n"
                f"Status: `{result['status']}`\n\nBuilder-authored, operator-runnable; grants no authority.\n").encode("utf-8")),
               ("RUN-TIER1.py", Path(__file__).read_bytes()),
               ("TIER1-RESULT.json", canonical(result) + b"\n")]
    with zipfile.ZipFile(evidence, "w", compression=zipfile.ZIP_STORED) as archive_zip:
        for name, raw in members:
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_STORED
            archive_zip.writestr(info, raw)
    print(json.dumps({"status": result["status"], "cases": len(cases), "failed": failed,
        "court_root": result["court_root"], "evidence": str(evidence),
        "evidence_sha256": sha(evidence.read_bytes()), **BOUNDARY}, sort_keys=True))
    return 0 if failed == 0 else 3


if __name__ == "__main__":
    raise SystemExit(main())
