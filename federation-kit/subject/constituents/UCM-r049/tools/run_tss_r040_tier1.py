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
    expected = set()
    for row in manifest.get("members", []):
        relative = PurePosixPath(row["path"])
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise ValueError("KIT_MEMBER_PATH_REFUSED")
        expected.add(relative.as_posix())
        raw = root_path.joinpath(*relative.parts).read_bytes()
        if sha(raw) != row["sha256"] or len(raw) != row["bytes"]:
            raise ValueError("KIT_MEMBER_MISMATCH:" + row["path"])
    actual = {path.relative_to(root_path).as_posix() for path in root_path.rglob("*")
              if path.is_file()}
    if actual != expected | {"KIT-MANIFEST.json"} or len(expected) != manifest.get("member_count"):
        raise ValueError("KIT_MEMBER_SET_MISMATCH")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kit-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    kit = args.kit_root.resolve()
    manifest = verify_kit(kit)
    if args.preflight_only:
        print(json.dumps({"status": "PASS", "adversarial_cases_executed": 0,
            "operator_kit_root": manifest["operator_kit_root"],
            "member_count": manifest["member_count"], "subject_imports": 0,
            **BOUNDARY}, sort_keys=True))
        return 0

    sys.path.insert(0, str(kit / "src"))
    from uclop.canonical import root
    from ucm.amcas_parity import build_amcas_registry, build_ucm_coverage_registry
    from ucm.temporal_state import (build_causal_cut, build_temporal_history,
        build_temporal_projection, compile_temporal_state_ir,
        evaluate_conditional_transition, reconstruct_from_base,
        run_temporal_demonstration_suite, temporal_state_contract,
        validate_temporal_history)

    cases: list[dict] = []
    def case(case_id: str, passed: bool, observed: str) -> None:
        cases.append({"case_id": case_id, "status": "PASS" if passed else "FAIL",
                      "observed": observed})
        print(f"[case {len(cases):03d}] {case_id}: {cases[-1]['status']}", flush=True)
        print(f"[summary] completed={len(cases)} failed={sum(x['status']=='FAIL' for x in cases)}", flush=True)

    def refuses(case_id: str, code: str, function) -> None:
        try:
            function(); case(case_id, False, "NO_REFUSAL")
        except ValueError as error:
            observed = getattr(error, "code", str(error).split("@", 1)[0])
            case(case_id, observed == code, observed if observed == code else
                 "UNEXPECTED_REFUSAL_SHA256:" + sha(str(error).encode("utf-8")))

    suite = run_temporal_demonstration_suite()
    demos = {row["demonstration_id"]: row for row in suite["demonstrations"]}
    receipt = json.loads((kit / "qualification/POSITIVE-QUALIFICATION.json").read_text(encoding="utf-8"))
    program = json.loads((kit / "program/tss-r040/PROGRAM.json").read_text(encoding="utf-8"))
    case("CONTROL-KIT-CLOSED-CUSTODY", manifest["member_count"] == len(manifest["members"]), "CLOSED")
    case("CONTROL-PROGRAM", program["engineering_revision"] == "r040" and program["case_count"] == 11, "r040")
    case("CONTROL-QUALIFICATION", receipt["status"] == "PASS_BUILDER_POSITIVE_STATIC" and receipt["program_root"] == program["program_root"], "PASS")
    case("CONTROL-EXPLICIT-MATRIX", suite["matrix_cell_count"] == 45 and sum(suite["matrix_status_counts"].values()) == 45, "45")
    case("CONTROL-MATRIX-CELL-ROOTS", all(row["cell_root"] == root({key: value for key, value in row.items() if key != "cell_root"}) for row in suite["matrix_cells"]), "ROOTED")
    case("CONTROL-THREE-REALIZATIONS", all(all(row["acceptance"].values()) for row in suite["demonstrations"]), "PASS")
    coverage = build_ucm_coverage_registry(build_amcas_registry())
    temporal = next(row for row in coverage["coverage_rows"] if row["element_id"] == "TEMPORAL_STATE")
    case("CONTROL-AMCAS-TSS-PARTIAL", temporal["coverage_status"] == "PARTIAL" and temporal["migration_status"] == "OPEN_OBLIGATION", temporal["coverage_status"])

    event_demo = demos["PIPPI_COURTHOUSE_WITHDRAWAL_RACE"]
    history = event_demo["histories"][0]
    altered = deepcopy(history); altered["events"][0]["payload"]["work_order_root"] = "f" * 64
    refuses("HISTORY-BYTE-MUTATION", "TSS_HISTORY_INVALID", lambda: validate_temporal_history(altered))
    archive = demos["ARCHIVE_BASE_SUFFIX_RETENTION_RECONSTRUCTION"]
    forged = deepcopy(archive["base_projection"]); forged["state"]["text"] = "alternate"
    forged["projection_root"] = root({key: value for key, value in forged.items() if key != "projection_root"})
    refuses("RESEALED-BASE-PROJECTION", "TSS_BASE_PROJECTION_MISMATCH", lambda: reconstruct_from_base(
        history=archive["history"], base_projection=forged, target_position=3,
        claim_level="LOGICAL_STATE"))

    expected = [{"history_id": row["history_id"], "stream_epoch": row["stream_epoch"],
                 "history_root": row["history_root"]}
                for row in sorted(event_demo["histories"], key=lambda value: value["history_id"])]
    refuses("CAUSAL-DENOMINATOR-SHRINK", "TSS_CAUSAL_CUT_DENOMINATOR_INVALID", lambda: build_causal_cut(
        histories=event_demo["histories"][:1], positions={"PIPPI-WORK-ORDER": 3},
        expected_histories=expected))
    swapped = deepcopy(expected); swapped[0]["history_root"] = "f" * 64
    refuses("CAUSAL-EXPECTED-ROOT-SWAP", "TSS_CAUSAL_CUT_EXPECTED_SCOPE_MISMATCH", lambda: build_causal_cut(
        histories=event_demo["histories"], positions={"COURTHOUSE-REVIEW": 2, "PIPPI-WORK-ORDER": 3},
        expected_histories=swapped))
    unresolved_history = build_temporal_history(history_id="UNRESOLVED", stream_epoch="r040",
        genesis_root="a" * 64, retention_horizons={"LOGICAL_STATE": 0}, events=[{
            "event_id": "one", "statement_kind": "FACT", "event_type": "DOCUMENT_SET",
            "schema_version": 1, "occurred_at": 1, "recorded_at": 1, "valid_from": 1,
            "valid_to": None, "governance_time": 1, "effect_time": None,
            "causation_refs": ["MISSING:two"], "correlation_id": "court",
            "payload": {"text": "x"}, "authority_root": None}])
    unresolved_expected = [{"history_id": "UNRESOLVED", "stream_epoch": "r040",
                            "history_root": unresolved_history["history_root"]}]
    unresolved = build_causal_cut(histories=[unresolved_history], positions={"UNRESOLVED": 1},
                                  expected_histories=unresolved_expected)
    case("UNRESOLVED-CAUSALITY-VISIBLE", unresolved["status"] == "INCOMPLETE_UNRESOLVED_CAUSALITY", unresolved["status"])
    bare = deepcopy(unresolved_history); bare_event = {key: value for key, value in bare["events"][0].items()
        if key not in {"schema", "history_id", "stream_epoch", "position", "previous_event_root", "event_ref", "event_root", *BOUNDARY.keys()}}
    bare_event["causation_refs"] = ["bare"]
    refuses("BARE-CAUSATION-REFUSED", "TSS_CAUSATION_SCOPE_INVALID", lambda: build_temporal_history(
        history_id="UNRESOLVED", stream_epoch="r040", genesis_root="a" * 64,
        retention_horizons={"LOGICAL_STATE": 0}, events=[bare_event]))
    refuses("UNIMPLEMENTED-REPLAY-MODE-REFUSED", "TSS_REPLAY_IMPLEMENTATION_UNAVAILABLE", lambda: build_temporal_projection(
        history=history, reducer_id="PIPPI_COURTHOUSE_WITHDRAWAL_V1", at_position=3,
        replay_mode="MIXED_VERSION", reader_versions=["REQUEST_SUBMITTED:v1", "REQUEST_WITHDRAWN:v1", "RESULT_RETURNED:v1"],
        claim_level="LOGICAL_STATE"))
    refuses("HISTORICAL-READER-OMITTED", "TSS_HISTORICAL_READER_MISSING", lambda: build_temporal_projection(
        history=history, reducer_id="PIPPI_COURTHOUSE_WITHDRAWAL_V1", at_position=3,
        replay_mode="STRICT_ORIGINAL", reader_versions=["REQUEST_SUBMITTED:v1"],
        claim_level="LOGICAL_STATE"))
    current = build_temporal_history(history_id="CURRENT", stream_epoch="r040", genesis_root="b" * 64,
        retention_horizons={"CURRENT_USE": 0}, events=[])
    refuses("CURRENT-USE-REQUIRES-CCP", "TSS_CURRENT_USE_REQUIRES_CCP", lambda: build_temporal_projection(
        history=current, reducer_id="TRANSACTIONAL_COUNTER_V1", at_position=0,
        replay_mode="STRICT_ORIGINAL", reader_versions=["COUNTER_INCREMENTED:v1"], claim_level="CURRENT_USE"))

    tx = demos["TRANSACTIONAL_CONDITIONAL_WRITE_AND_DELIVERY_RECOVERY"]
    case("STALE-HEAD-REFUSED", tx["decisions"][1]["status"] == "REFUSE_CONFLICT", tx["decisions"][1]["status"])
    case("RANGE-PREDICATE-CONFLICT", tx["decisions"][2]["reason_codes"] == ["WRITE_WINDOW_EMPTY"], tx["decisions"][2]["status"])
    changed = deepcopy(temporal_state_contract()); changed["invariants"] = changed["invariants"][:-1]
    changed["contract_root"] = root({key: value for key, value in changed.items() if key != "contract_root"})
    refuses("CONTRACT-DENOMINATOR-SHRINK", "TSS_CONTRACT_INVALID", lambda: compile_temporal_state_ir(changed))
    original_cell = next(row for row in suite["matrix_cells"]
                         if row["status"] != "PASS_DEMONSTRATED")
    laundered = deepcopy(original_cell); laundered["status"] = "PASS_DEMONSTRATED"
    laundered["cell_root"] = root({key: value for key, value in laundered.items() if key != "cell_root"})
    recomputed = next(row for row in run_temporal_demonstration_suite()["matrix_cells"]
                      if row["realization_id"] == original_cell["realization_id"]
                      and row["invariant_id"] == original_cell["invariant_id"])
    case("MATRIX-CELL-RESEALED-LAUNDERING", laundered != recomputed, "REFUSED_BY_EXACT_RECOMPUTE")
    case("CONTROL-NO-AUTHORITY", all(row.get("authority_effect") == "NONE" for row in suite["demonstrations"]), "NONE")

    failed = sum(row["status"] == "FAIL" for row in cases)
    result_body = {"schema": "mosaic.ucm.tss-r040-tier1-result.v0.1",
        "operator_kit_root": manifest["operator_kit_root"], "cases": cases,
        "case_count": len(cases), "failed": failed,
        "status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR", **BOUNDARY}
    result = {**result_body, "court_root": sha(canonical(result_body))}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    evidence = args.out_dir / f"UCM-r040-TSS-TIER1-EVIDENCE-{result['court_root'][:16]}.zip"
    report = ("# UCM r040 TSS Tier 1 evidence\n\nStatus: `" + result["status"] +
              "`\n\nBuilder-authored, operator-runnable; grants no authority.\n").encode("utf-8")
    members = [("REPORT.md", report), ("RUN-TIER1.py", Path(__file__).read_bytes()),
               ("TIER1-RESULT.json", canonical(result) + b"\n")]
    with zipfile.ZipFile(evidence, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive_zip:
        for name, raw in members:
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_DEFLATED
            archive_zip.writestr(info, raw)
    print(json.dumps({"status": result["status"], "cases": len(cases), "failed": failed,
        "court_root": result["court_root"], "evidence": str(evidence),
        "evidence_sha256": sha(evidence.read_bytes()), **BOUNDARY}, sort_keys=True))
    return 0 if failed == 0 else 3


if __name__ == "__main__":
    raise SystemExit(main())
