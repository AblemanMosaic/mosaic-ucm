#!/usr/bin/env python3
"""Builder-authored, operator-runnable r047 convergence Tier 1 court."""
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


def safe(name):
    path = PurePosixPath(name)
    if (not name or name != path.as_posix() or path.is_absolute()
            or any(part in {"", ".", ".."} for part in path.parts)):
        raise ValueError("UNSAFE_MEMBER_PATH")
    return name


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
        raw = root_path.joinpath(*PurePosixPath(name).parts).read_bytes()
        if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
            raise ValueError("KIT_MEMBER_MISMATCH")
    return manifest


def run_case(root_path, case_id, test_id):
    env = os.environ.copy(); env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(root_path / "src")
    completed = subprocess.run([sys.executable, "-B", "-m", "unittest", "-q", test_id],
        cwd=root_path, env=env, capture_output=True, text=True)
    status = "PASS" if completed.returncode == 0 else "FAIL"
    print(f"[case {run_case.sequence:03d}] {case_id}: {status}", flush=True)
    run_case.sequence += 1
    return {"case_id": case_id, "test_id": test_id, "status": status,
        "exit_code": completed.returncode,
        "stdout_sha256": sha(completed.stdout.encode("utf-8")),
        "stderr_sha256": sha(completed.stderr.encode("utf-8"))}


run_case.sequence = 1


def evidence_zip(result):
    result_raw = canonical(result) + b"\n"
    manifest_body = {"schema": "mosaic.ucm.r047-tier1-evidence-manifest.v0.1",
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
    cases = [
        ("SYNTHETIC-CLOSURE-EVIDENCE-REFUSED",
         "tests.test_review_convergence.ReviewConvergenceTests.test_synthetic_or_unresolved_closure_evidence_refuses"),
        ("PRODUCER-ROOT-SWAP-REFUSED",
         "tests.test_review_convergence.ReviewConvergenceTests.test_resealed_producer_swap_refuses_catalog_rederivation"),
        ("MUTATION-SEQUENCE-INJECTION-REFUSED",
         "tests.test_review_convergence.ReviewConvergenceTests.test_mutation_sequence_injection_refuses"),
        ("ATTACK-ID-LIST-IS-NOT-EVIDENCE",
         "tests.test_review_convergence.ReviewConvergenceTests.test_missing_attack_observations_hold_freeze"),
        ("EVALUATION-ROOT-SUBSTITUTION-REFUSED",
         "tests.test_review_convergence.ReviewConvergenceTests.test_resealed_evaluation_cannot_freeze"),
        ("SEMANTIC-RECEIPT-EXCLUDES-TIMING-AND-LOCAL-PATH",
         "tests.test_review_convergence.ReviewConvergenceTests.test_timing_and_local_path_are_not_semantic_tool_inputs"),
        ("DASHBOARD-DISCOVERS-CONVERGENCE-CAMPAIGN",
         "tests.test_review_convergence_integration.ReviewConvergenceIntegrationTests.test_dashboard_discovers_convergence_campaign"),
        ("CONTROL-RESOLVED-POST-MUTATION-CLOSURE",
         "tests.test_review_convergence.ReviewConvergenceTests.test_two_resolved_post_mutation_passes_can_freeze"),
    ]
    results = [run_case(kit, case_id, test_id) for case_id, test_id in cases]
    failed = sum(row["status"] != "PASS" for row in results)
    body = {"schema": "mosaic.ucm.r047-convergence-tier1-result.v0.1",
        "operator_kit_root": manifest["manifest_root"],
        "subject_root": manifest["subject_root"],
        "mutation_journal_root": manifest["mutation_journal_root"],
        "cases": results, "case_count": len(results), "failed": failed,
        "status": "PASS" if failed == 0 else "HOLD_FOR_REPAIR",
        "builder_authored": True, "operator_executed": True,
        "authority_effect": "NONE", "standing": "INFORMATION_ONLY",
        "real_a5": False, "g0": "CLOSED"}
    result = {**body, "court_root": sha(canonical(body))}
    raw = evidence_zip(result); out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    name = f"UCM-r047-REVIEW-CONVERGENCE-TIER1-EVIDENCE-{result['court_root'][:16]}.zip"
    (out / name).write_bytes(raw)
    print(json.dumps({"status": result["status"], "cases": len(results), "failed": failed,
        "court_root": result["court_root"], "evidence": name,
        "evidence_sha256": sha(raw), **BOUNDARY}, sort_keys=True), flush=True)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
