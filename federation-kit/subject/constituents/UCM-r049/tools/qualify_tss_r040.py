#!/usr/bin/env python3
"""Hermetically qualify the bounded r040 TSS closure without running Tier 1."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
TEST_IDS = (
    "tests.test_temporal_state.TemporalStateTests.test_archive_base_suffix_correction_and_horizon",
    "tests.test_temporal_state.TemporalStateTests.test_contract_separates_cm1_cm2_owners_and_lowering",
    "tests.test_temporal_state.TemporalStateTests.test_public_abi_profile_atlas_and_pippi_context_converge",
    "tests.test_temporal_state.TemporalStateTests.test_three_realizations_pass_fixed_matrix",
    "tests.test_temporal_state.TemporalStateTests.test_transactional_conditional_write_and_delivery_record_recovery",
    "tests.test_temporal_state.TemporalStateTests.test_withdrawal_race_keeps_late_result_but_does_not_admit_it",
)


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def verify_denominator() -> tuple[dict, list[dict]]:
    program = json.loads((ROOT / "program/tss-r040/PROGRAM.json").read_text(encoding="utf-8"))
    denominator = json.loads((ROOT / "program/tss-r040/SOURCE-DENOMINATOR.json").read_text(encoding="utf-8"))
    body = {key: value for key, value in denominator.items() if key != "source_denominator_root"}
    if sha(canonical(body)) != denominator.get("source_denominator_root"):
        raise SystemExit("TSS_R040_SOURCE_DENOMINATOR_ROOT_INVALID")
    if program.get("source_denominator_root") != denominator["source_denominator_root"]:
        raise SystemExit("TSS_R040_PROGRAM_DENOMINATOR_MISMATCH")
    observed = []
    for row in denominator["members"]:
        path = ROOT / row["path"]
        if not path.is_file() or path.is_symlink():
            raise SystemExit("TSS_R040_SOURCE_MEMBER_MISSING_OR_ALIAS:" + row["path"])
        raw = path.read_bytes()
        current = {"path": row["path"], "bytes": len(raw), "sha256": sha(raw)}
        if current != row:
            raise SystemExit("TSS_R040_SOURCE_MEMBER_MISMATCH:" + row["path"])
        observed.append(current)
    if observed != denominator["members"] or len(observed) != denominator["member_count"]:
        raise SystemExit("TSS_R040_SOURCE_SET_MISMATCH")
    return program, observed


def run_checked(command: list[str], *, cwd: Path, env: dict[str, str], code: str) -> None:
    run = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True)
    if run.returncode:
        sys.stderr.write(run.stdout); sys.stderr.write(run.stderr)
        raise SystemExit(code)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve(); scratch = args.scratch.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
                "PYTHONNOUSERSITE": "1", "TEMP": str(scratch), "TMP": str(scratch)})
    env.pop("PYTHONPATH", None); env.pop("PYTHONHOME", None)
    program, before = verify_denominator()

    source = str(ROOT / "src")
    repository = str(ROOT)
    probe_code = (
        "import hashlib,json,pathlib,sys;"
        f"sys.path[:0]=[{source!r},{repository!r}];"
        "import ucm,ucm.temporal_state,uclop.canonical;"
        "mods=[ucm,ucm.temporal_state,uclop.canonical];"
        "rows=[{'module':m.__name__,'path':str(pathlib.Path(m.__file__).resolve()),"
        "'sha256':hashlib.sha256(pathlib.Path(m.__file__).read_bytes()).hexdigest()} for m in mods];"
        "print(json.dumps(rows,sort_keys=True))")
    probe = subprocess.run([sys.executable, "-I", "-B", "-c", probe_code], cwd=scratch,
                           env=env, text=True, capture_output=True)
    if probe.returncode:
        sys.stderr.write(probe.stdout); sys.stderr.write(probe.stderr)
        raise SystemExit("TSS_R040_IMPORT_PROBE_FAILED")
    imports = json.loads(probe.stdout)
    expected_paths = {(ROOT / "src/ucm/__init__.py").resolve(),
                      (ROOT / "src/ucm/temporal_state.py").resolve(),
                      (ROOT / "src/uclop/canonical.py").resolve()}
    if {Path(row["path"]) for row in imports} != expected_paths:
        raise SystemExit("TSS_R040_SOURCE_IMPORT_SHADOWED")

    for tool, extra in (("build_tss_r040_assets.py", ["--check"]),
                        ("build_tss_r040_program.py", ["--check"]),
                        ("check_active_generated_contracts.py", [])):
        run_checked([sys.executable, "-I", "-B", str(ROOT / "tools" / tool), *extra],
                    cwd=scratch, env=env, code="TSS_R040_GENERATED_PARITY_FAILED:" + tool)

    test_code = (
        "import sys,unittest;"
        f"sys.path[:0]=[{source!r},{repository!r}];"
        f"ids={list(TEST_IDS)!r};"
        "suite=unittest.TestLoader().loadTestsFromNames(ids);"
        "result=unittest.TextTestRunner(verbosity=1).run(suite);"
        "raise SystemExit(0 if result.wasSuccessful() and result.testsRun==len(ids) else 1)")
    run_checked([sys.executable, "-I", "-B", "-c", test_code], cwd=scratch, env=env,
                code="TSS_R040_POSITIVE_QUALIFICATION_FAILED")
    _, after = verify_denominator()
    if before != after:
        raise SystemExit("TSS_R040_SOURCE_CHANGED_DURING_QUALIFICATION")

    suite = json.loads((ROOT / "examples/temporal-state-systems/DEMONSTRATION-SUITE.json")
                       .read_text(encoding="utf-8"))
    body = {
        "schema": "mosaic.ucm.tss-r040-positive-qualification.v0.1",
        "version": "v0.1", "engineering_revision": "r040",
        "program_root": program["program_root"],
        "source_denominator_root": program["source_denominator_root"],
        "source_verified_before_and_after": True, "source_imports": imports,
        "suite_root": suite["suite_root"], "test_ids": list(TEST_IDS),
        "test_count": len(TEST_IDS), "test_id_set_root": sha(canonical(list(TEST_IDS))),
        "realization_count": suite["realization_count"],
        "matrix_cell_count": suite["matrix_cell_count"],
        "matrix_status_counts": suite["matrix_status_counts"],
        "status": "PASS_BUILDER_POSITIVE_STATIC",
        "operator_tier1_executed": False, "adversarial_cases_executed": 0,
        **BOUNDARY,
    }
    receipt = {**body, "qualification_root": sha(canonical(body))}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(canonical(receipt) + b"\n")
    print(json.dumps({"status": "PASS", "qualification_root": receipt["qualification_root"],
                      "test_count": len(TEST_IDS), **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
