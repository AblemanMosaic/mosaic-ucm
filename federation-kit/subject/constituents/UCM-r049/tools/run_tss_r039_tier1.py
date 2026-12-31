from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import zipfile

BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FIXED = (1980, 1, 1, 0, 0, 0)


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def verify_kit(root: Path) -> dict:
    manifest = json.loads((root / "KIT-MANIFEST.json").read_text(encoding="utf-8"))
    body = {key: value for key, value in manifest.items() if key != "operator_kit_root"}
    if manifest.get("operator_kit_root") != sha(canonical(body)):
        raise ValueError("KIT_MANIFEST_ROOT_INVALID")
    for row in manifest["members"]:
        raw = (root / row["path"]).read_bytes()
        if sha(raw) != row["sha256"] or len(raw) != row["bytes"]:
            raise ValueError("KIT_MEMBER_MISMATCH:" + row["path"])
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--kit-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True); parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args(); kit = args.kit_root.resolve(); manifest = verify_kit(kit)
    if args.preflight_only:
        print(json.dumps({"status": "PASS", "adversarial_cases_executed": 0,
            "operator_kit_root": manifest["operator_kit_root"],
            "member_count": manifest["member_count"], "subject_imports": 0, **BOUNDARY}, sort_keys=True))
        return 0
    sys.path.insert(0, str(kit / "src"))
    from uclop.canonical import root
    from ucm.amcas_parity import build_amcas_registry
    from ucm.pippi_adaptive import mediation_library
    from ucm.pippi_constitution import build_constitutional_standards_atlas
    from ucm.temporal_state import (build_causal_cut, build_temporal_projection,
        compile_temporal_state_ir, evaluate_conditional_transition,
        run_temporal_demonstration, run_temporal_demonstration_suite,
        temporal_state_contract, validate_temporal_history)

    cases: list[dict] = []
    def case(case_id: str, passed: bool, observed: str) -> None:
        cases.append({"case_id": case_id, "status": "PASS" if passed else "FAIL",
                      "observed": observed})
        print(f"[case {len(cases):03d}] {case_id}: {cases[-1]['status']}", flush=True)
        print(f"[summary] completed={len(cases)} failed={sum(x['status']=='FAIL' for x in cases)}", flush=True)
    def refuses(case_id: str, code: str, function) -> None:
        try: function(); case(case_id, False, "NO_REFUSAL")
        except ValueError as error:
            message = str(error)
            observed = code if code in message else "UNEXPECTED_REFUSAL_SHA256:" + sha(message.encode())
            case(case_id, code in message, observed)

    contract = temporal_state_contract(); suite = run_temporal_demonstration_suite()
    case("CONTROL-CONTRACT", compile_temporal_state_ir(contract)["obligation_count"] == 15, "COMPILED")
    case("CONTROL-THREE-REALIZATIONS", suite["status"] == "PASS_THREE_BOUNDED_REALIZATIONS", "SUITE")
    case("CONTROL-FIXED-MATRIX", suite["matrix_cell_count"] == 45, "45")
    demos = {row["demonstration_id"]: row for row in suite["demonstrations"]}
    case("CONTROL-PIPPI-COURTHOUSE", all(demos["PIPPI_COURTHOUSE_WITHDRAWAL_RACE"]["acceptance"].values()), "PASS")
    case("CONTROL-TRANSACTIONAL", all(demos["TRANSACTIONAL_CONCURRENT_WRITE_AND_INTERRUPTED_DELIVERY"]["acceptance"].values()), "PASS")
    case("CONTROL-ARCHIVE", all(demos["ARCHIVE_BASE_SUFFIX_RETENTION_RECONSTRUCTION"]["acceptance"].values()), "PASS")
    history = demos["PIPPI_COURTHOUSE_WITHDRAWAL_RACE"]["histories"][0]
    altered = deepcopy(history); altered["events"][0]["payload"]["work_order_root"] = "f" * 64
    refuses("HISTORY-BYTE-MUTATION", "TSS_HISTORY_INVALID", lambda: validate_temporal_history(altered))
    altered = deepcopy(history); altered["head_root"] = "f" * 64
    refuses("HISTORY-HEAD-SWAP", "TSS_HISTORY_INVALID", lambda: validate_temporal_history(altered))
    refuses("HISTORICAL-READER-OMITTED", "TSS_HISTORICAL_READER_MISSING", lambda: build_temporal_projection(
        history=history, reducer_id="PIPPI_COURTHOUSE_WITHDRAWAL_V1", at_position=3,
        replay_mode="STRICT_ORIGINAL", reader_versions=["REQUEST_SUBMITTED:v1"], claim_level="CURRENT_USE"))
    refuses("CAUSAL-DENOMINATOR-SHRINK", "TSS_CAUSAL_CUT_DENOMINATOR_INVALID", lambda: build_causal_cut(
        histories=demos["PIPPI_COURTHOUSE_WITHDRAWAL_RACE"]["histories"], positions={"PIPPI-WORK-ORDER": 3}))
    tx = demos["TRANSACTIONAL_CONCURRENT_WRITE_AND_INTERRUPTED_DELIVERY"]; tx_history = tx["history"]
    stale = evaluate_conditional_transition(history=tx_history, expected_history_head_root="5" * 64,
        read_predicates=[{"predicate_id": "HEAD", "kind": "HEAD_EQUALS", "expected": "5" * 64}],
        proposed_events=[deepcopy(tx_history["events"][0])])
    case("STALE-HEAD-REFUSED", stale["status"] == "REFUSE_CONFLICT", stale["status"])
    duplicate = evaluate_conditional_transition(history=tx_history, expected_history_head_root=tx_history["head_root"],
        read_predicates=[{"predicate_id": "ABSENT", "kind": "EVENT_ID_ABSENT", "expected": "writer-a"}],
        proposed_events=[deepcopy(tx_history["events"][0])])
    case("ABSENCE-PREDICATE-PRESERVED", duplicate["status"] == "REFUSE_CONFLICT", duplicate["status"])
    archive = demos["ARCHIVE_BASE_SUFFIX_RETENTION_RECONSTRUCTION"]
    refuses("RETENTION-HORIZON-REFUSED", "TSS_RECONSTRUCTION_BEFORE_HORIZON_REFUSED", lambda: build_temporal_projection(
        history=archive["history"], reducer_id="ARCHIVE_DOCUMENT_V1", at_position=0,
        replay_mode="STRICT_ORIGINAL", reader_versions=["DOCUMENT_SET:v1"], claim_level="EXACT_BYTES"))
    changed = deepcopy(contract); changed["invariants"] = changed["invariants"][:-1]
    changed["contract_root"] = root({k: v for k, v in changed.items() if k != "contract_root"})
    refuses("CONTRACT-DENOMINATOR-SHRINK", "TSS_CONTRACT_INVALID", lambda: compile_temporal_state_ir(changed))
    library = mediation_library(); case("CONTROL-PIPPI-RULE", any(r["rule_id"] == "TEMPORAL_STATE_DISCIPLINE" for r in library["rules"]), "BOUND")
    atlas = build_constitutional_standards_atlas(); case("CONTROL-ATLAS-CO-PROJECTION", any(r["projection_id"] == "TEMPORAL_STATE_AND_RECOVERY" for r in atlas["co_projections"]), "BOUND")
    registry = build_amcas_registry(); case("CONTROL-AMCAS-TSS", any(r["element_id"] == "TEMPORAL_STATE" for r in registry["elements"]), "BOUND")
    case("CONTROL-NO-AUTHORITY", all(row.get("authority_effect") == "NONE" for row in suite["demonstrations"]), "NONE")
    failed = sum(row["status"] == "FAIL" for row in cases)
    result_body = {"schema": "mosaic.ucm.tss-r039-tier1-result.v0.1",
        "operator_kit_root": manifest["operator_kit_root"], "cases": cases,
        "case_count": len(cases), "failed": failed,
        "status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR", **BOUNDARY}
    result = {**result_body, "court_root": sha(canonical(result_body))}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    evidence = args.out_dir / f"UCM-r039-TSS-TIER1-EVIDENCE-{result['court_root'][:16]}.zip"
    report = ("# UCM r039 TSS Tier 1 evidence\n\nStatus: `" + result["status"] +
              "`\n\nBuilder-authored, operator-runnable; grants no authority.\n").encode()
    members = [("REPORT.md", report), ("TIER1-RESULT.json", canonical(result) + b"\n")]
    with zipfile.ZipFile(evidence, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive_zip:
        for name, raw in members:
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_DEFLATED
            archive_zip.writestr(info, raw)
    print(json.dumps({"status": result["status"], "cases": len(cases), "failed": failed,
        "court_root": result["court_root"], "evidence": str(evidence),
        "evidence_sha256": sha(evidence.read_bytes()), **BOUNDARY}, sort_keys=True))
    return 0 if failed == 0 else 3


if __name__ == "__main__": raise SystemExit(main())
