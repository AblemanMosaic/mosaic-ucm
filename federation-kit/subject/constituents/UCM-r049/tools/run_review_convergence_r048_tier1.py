#!/usr/bin/env python3
"""Builder-authored, operator-runnable r048 convergence Tier 1 court."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import zipfile


BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FIXED = (1980, 1, 1, 0, 0, 0)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verify_kit(root_path):
    manifest = load(root_path / "KIT-MANIFEST.json")
    body = {key: value for key, value in manifest.items() if key != "manifest_root"}
    if sha(canonical(body)) != manifest.get("manifest_root"):
        raise ValueError("KIT_MANIFEST_ROOT_INVALID")
    expected = {row["path"]: row for row in manifest["members"]}
    observed = {path.relative_to(root_path).as_posix() for path in root_path.rglob("*")
                if path.is_file() and path.name != "KIT-MANIFEST.json"}
    if observed != set(expected):
        raise ValueError("KIT_MEMBER_SET_MISMATCH")
    for name, row in expected.items():
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("KIT_MEMBER_PATH_INVALID")
        raw = root_path.joinpath(*path.parts).read_bytes()
        if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
            raise ValueError("KIT_MEMBER_MISMATCH:" + name)
    return manifest


def verify_candidate(root_path, candidate):
    rows = candidate["members"]
    if candidate["member_count"] != len(rows):
        raise ValueError("CANDIDATE_DENOMINATOR_INVALID")
    for row in rows:
        path = root_path.joinpath(*PurePosixPath(row["path"]).parts)
        raw = path.read_bytes()
        if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
            raise ValueError("CANDIDATE_MEMBER_MISMATCH:" + row["path"])
    return root_path


def evidence_zip(result):
    result_raw = canonical(result) + b"\n"
    manifest_body = {
        "schema": "mosaic.ucm.r048-tier1-evidence-manifest.v0.1",
        "members": [{"path": "TIER1-RESULT.json", "bytes": len(result_raw),
                     "sha256": sha(result_raw)}], "member_count": 1, **BOUNDARY}
    manifest = {**manifest_body, "manifest_root": sha(canonical(manifest_body))}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, raw in (("EVIDENCE-MANIFEST.json", canonical(manifest) + b"\n"),
                          ("TIER1-RESULT.json", result_raw)):
            info = zipfile.ZipInfo(name, FIXED); info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED; info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args(); kit = args.kit_root.resolve()
    manifest = verify_kit(kit)
    if args.preflight_only:
        print(json.dumps({"status": "PASS", "operator_kit_root": manifest["manifest_root"],
            "member_count": manifest["member_count"], "adversarial_cases_executed": 0,
            "subject_imports": 0, **BOUNDARY}, sort_keys=True))
        return 0
    if args.out_dir is None:
        raise SystemExit("OUT_DIR_REQUIRED")

    sys.path.insert(0, str(kit / "src")); sys.path.append(str(kit)); sys.path.append(str(kit / "tools"))
    from uclop.canonical import root
    from ucm.operator_controls import build_operator_case_result
    from review_convergence_r048_attacks import run_attack_denominator

    campaign = kit / "campaign/review-convergence-r048"
    candidate = load(campaign / "CANDIDATE-MANIFEST.json")
    journal = load(campaign / "MUTATION-JOURNAL.json")
    evaluation = load(campaign / "REVIEW-CONVERGENCE-EVALUATION.json")
    freeze = load(campaign / "REVIEW-CONVERGENCE-FREEZE.json")
    admission = load(campaign / "REVIEW-PACKAGING-ADMISSION.json")
    cases = []

    verify_candidate(kit, candidate)
    cases.append(build_operator_case_result(
        case_id="CONTROL-EXACT-CANDIDATE", status="PASS", expected_code=None,
        observed_code="PASS", evidence_root=candidate["candidate_root"]))
    if (evaluation["phase"] != "FREEZE_READY" or not evaluation["freeze_eligible"]
            or freeze["frozen_candidate_root"] != candidate["candidate_root"]
            or admission["freeze_root"] != freeze["freeze_root"]):
        raise ValueError("R048_FREEZE_BINDING_INVALID")
    cases.append(build_operator_case_result(
        case_id="CONTROL-FREEZE-AND-PACKAGING-ADMISSION", status="PASS",
        expected_code=None, observed_code="PASS", evidence_root=admission["admission_root"]))

    env = os.environ.copy(); env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(kit / "src") + os.pathsep + str(kit)
    check = subprocess.run(
        [sys.executable, "-B", "tools/build_review_convergence_r048_campaign.py", "--check"],
        cwd=kit, env=env, capture_output=True, text=True)
    if check.returncode != 0:
        raise ValueError("R048_CAMPAIGN_REPLAY_FAILED")
    cases.append(build_operator_case_result(
        case_id="CONTROL-CAMPAIGN-REPLAY", status="PASS", expected_code=None,
        observed_code="PASS", evidence_root=root({"stdout": sha(check.stdout.encode("utf-8")),
                                                   "stderr": sha(check.stderr.encode("utf-8"))})))

    attacks = run_attack_denominator(
        subject_root=candidate["candidate_root"],
        mutation_journal_root=journal["mutation_journal_root"],
        producer_paths=[kit / "tools/review_convergence_r048_attacks.py",
                        kit / "src/ucm/review_convergence.py",
                        kit / "src/ucm/review_evidence.py",
                        kit / "src/ucm/review_anchors.py",
                        kit / "src/ucm/pippi_dashboard.py"],
        producer_root=kit)
    cases.extend(attacks["case_results"])
    cases.append(build_operator_case_result(
        case_id="CONTROL-AUTHORITY-CEILING", status="PASS", expected_code=None,
        observed_code="NONE", evidence_root=root(BOUNDARY)))
    for index, case in enumerate(cases, start=1):
        print(f"[case {index:03d}] {case['case_id']}: {case['status']}", flush=True)
    failed = sum(row["status"] != "PASS" for row in cases)
    body = {"schema": "mosaic.ucm.r048-convergence-tier1-result.v0.1",
            "operator_kit_root": manifest["manifest_root"],
            "subject_root": candidate["candidate_root"],
            "mutation_journal_root": journal["mutation_journal_root"],
            "freeze_root": freeze["freeze_root"],
            "packaging_admission_root": admission["admission_root"],
            "cases": cases, "case_count": len(cases), "failed": failed,
            "status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR",
            "builder_authored": True, "operator_executed": True, **BOUNDARY}
    result = {**body, "court_root": sha(canonical(body))}
    raw = evidence_zip(result); out = args.out_dir.resolve(); out.mkdir(parents=True, exist_ok=True)
    name = f"UCM-r048-REVIEW-CONVERGENCE-TIER1-EVIDENCE-{result['court_root'][:16]}.zip"
    (out / name).write_bytes(raw)
    print(json.dumps({"status": result["status"], "cases": len(cases), "failed": failed,
        "court_root": result["court_root"], "evidence": name,
        "evidence_sha256": sha(raw), **BOUNDARY}, sort_keys=True), flush=True)
    return 0 if failed == 0 else 1


def entrypoint():
    try:
        return main()
    except Exception as exc:
        body = {
            "schema": "mosaic.ucm.r048-convergence-tier1-fault.v0.1",
            "status": "HOLD_FOR_REPAIR",
            "exception_type": type(exc).__name__,
            "exception_message_sha256": sha(str(exc).encode("utf-8")),
            "builder_authored": True,
            "operator_executed": True,
            **BOUNDARY,
        }
        result = {**body, "court_root": sha(canonical(body))}
        if "--out-dir" in sys.argv:
            index = sys.argv.index("--out-dir")
            if index + 1 < len(sys.argv):
                out = Path(sys.argv[index + 1]).resolve()
                out.mkdir(parents=True, exist_ok=True)
                raw = evidence_zip(result)
                name = ("UCM-r048-REVIEW-CONVERGENCE-TIER1-FAULT-" +
                        result["court_root"][:16] + ".zip")
                (out / name).write_bytes(raw)
                print(json.dumps({"status": "HOLD_FOR_REPAIR", "court_root": result["court_root"],
                    "evidence": name, "evidence_sha256": sha(raw), **BOUNDARY}, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(entrypoint())

