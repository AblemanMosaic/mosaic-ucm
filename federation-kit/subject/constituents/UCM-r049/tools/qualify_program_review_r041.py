#!/usr/bin/env python3
"""Hermetically qualify the r041 Program Graph and Typed Review boundary."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE", "real_a5": False, "g0": "CLOSED"}
TEST_IDS = (
    "tests/test_program_graph.py::test_program_graph_projects_ready_work_and_never_authorizes",
    "tests/test_program_graph.py::test_program_graph_refuses_unproven_acceptance_closure",
    "tests/test_program_graph.py::test_program_graph_refuses_prerequisite_cycle",
    "tests/test_program_graph.py::test_program_graph_refuses_resealed_denominator_without_expected_root",
    "tests/test_program_graph.py::test_program_graph_public_abi_and_contract",
    "tests/test_program_graph.py::test_tool_response_context_refuses_resealed_narrowing_against_expected_root",
    "tests/test_program_graph.py::test_operator_preflight_cli_does_not_require_evidence_output_directory",
    "tests/test_program_graph.py::test_operator_source_denominator_has_complete_local_import_closure",
    "tests/test_program_graph.py::test_operator_control_rehearsal_cli_does_not_require_evidence_output_directory",
    "tests/test_typed_review.py::test_typed_review_saturates_only_after_declared_quiet_window",
    "tests/test_typed_review.py::test_typed_review_refuses_proxy_predicate",
    "tests/test_typed_review.py::test_open_finding_prevents_saturation",
    "tests/test_typed_review.py::test_missing_obligation_is_unknown_and_cannot_saturate",
    "tests/test_typed_review.py::test_typed_review_refuses_resealed_plan_denominator_without_expected_root",
)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_rows():
    denominator = json.loads((ROOT / "program/program-review-r041/SOURCE-DENOMINATOR.json").read_text(encoding="utf-8"))
    paths = {row["path"] for row in denominator["members"]}
    paths.update(path.relative_to(ROOT).as_posix() for path in (ROOT / "program/program-review-r041").glob("*.json"))
    paths.update({"tools/qualify_program_review_r041.py", "tools/run_program_review_r041_tier1.py",
                  "tools/build_program_review_r041_operator_kit.py"})
    rows = []
    for name in sorted(paths):
        path = ROOT / name
        if not path.is_file() or path.is_symlink(): raise SystemExit("R041_QUALIFICATION_SOURCE_MISSING:" + name)
        raw = path.read_bytes(); rows.append({"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
    return rows


def run(command, env):
    completed = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
    return {"command_id": command[1] if len(command) > 1 else command[0], "argv": command,
            "exit_code": completed.returncode,
            "stdout_sha256": hashlib.sha256(completed.stdout.encode("utf-8")).hexdigest(),
            "stderr_sha256": hashlib.sha256(completed.stderr.encode("utf-8")).hexdigest()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "evidence/program-review-r041/POSITIVE-QUALIFICATION.json")
    args = parser.parse_args(argv)
    rows_before = source_rows(); source_root = hashlib.sha256(canonical(rows_before)).hexdigest()
    env = os.environ.copy(); env["PYTHONPATH"] = str(ROOT / "src"); env["PYTHONDONTWRITEBYTECODE"] = "1"
    checks = [
        run([sys.executable, "tools/build_program_review_r041_demo.py", "--check"], env),
        run([sys.executable, "tools/build_program_review_r041_program.py", "--check"], env),
        run([sys.executable, "tools/build_public_vocabulary.py", "--check"], env),
    ]
    test = run([sys.executable, "-m", "pytest", "-q", *TEST_IDS], env)
    contract_commands = []
    for command in ("program-graph-contract", "typed-review-contract"):
        contract_commands.append(run([sys.executable, "-m", "ucm.pippi_cli", command], env))
    rows_after = source_rows()
    status = "PASS" if (rows_before == rows_after and all(row["exit_code"] == 0 for row in [*checks, test, *contract_commands])) else "FAIL"
    body = {
        "schema": "mosaic.ucm.program-review-r041-positive-qualification.v0.1",
        "version": "v0.1", "engineering_revision": "r041",
        "source_manifest": rows_before, "source_manifest_root": source_root,
        "source_unchanged_after": rows_before == rows_after,
        "program_root": json.loads((ROOT / "program/program-review-r041/PROGRAM.json").read_text(encoding="utf-8"))["program_root"],
        "demonstration_root": json.loads((ROOT / "examples/program-review-r041/DEMONSTRATION.json").read_text(encoding="utf-8"))["demonstration_root"],
        "program_graph_contract_root": json.loads((ROOT / "spec/PIPPI-PROGRAM-GRAPH-CONTRACT.json").read_text(encoding="utf-8"))["contract_root"],
        "typed_review_contract_root": json.loads((ROOT / "spec/PIPPI-TYPED-REVIEW-PROGRAM-CONTRACT.json").read_text(encoding="utf-8"))["contract_root"],
        "test_ids": list(TEST_IDS), "test_id_set_root": hashlib.sha256(canonical(list(TEST_IDS))).hexdigest(),
        "test_result": test, "generator_checks": checks, "cli_contract_checks": contract_commands,
        "cli_abi_status": "PASS" if all(row["exit_code"] == 0 for row in contract_commands) else "FAIL",
        "python": {"implementation": sys.implementation.name, "major": sys.version_info.major,
                   "minor": sys.version_info.minor, "patch": sys.version_info.micro},
        "status": status, "adversarial_cases_executed": 0, "execution_authorized": False, **BOUNDARY,
    }
    receipt = {**body, "qualification_root": hashlib.sha256(canonical(body)).hexdigest()}
    args.out.parent.mkdir(parents=True, exist_ok=True); args.out.write_bytes(canonical(receipt) + b"\n")
    print(json.dumps({"status": status, "qualification_root": receipt["qualification_root"],
                      "tests": len(TEST_IDS), "source_members": len(rows_before),
                      "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
