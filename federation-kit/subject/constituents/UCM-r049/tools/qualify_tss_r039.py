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
TEST_IDS = tuple(sorted({value[1] for value in __import__("build_tss_r039_program").CASES.values()}))


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True); args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ); env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
        "PYTHONPATH": str(ROOT / "src") + os.pathsep + str(ROOT) + os.pathsep + str(ROOT / "tests"),
        "TMP": str(args.scratch), "TEMP": str(args.scratch)})
    run = subprocess.run([sys.executable, "-B", "-m", "unittest", *TEST_IDS],
        cwd=ROOT, env=env, capture_output=True, text=True)
    if run.returncode: raise SystemExit("TSS_R039_POSITIVE_QUALIFICATION_FAILED\n" + run.stdout + run.stderr)
    program = json.loads((ROOT / "program/tss-r039/PROGRAM.json").read_text(encoding="utf-8"))
    suite = json.loads((ROOT / "examples/temporal-state-systems/DEMONSTRATION-SUITE.json").read_text(encoding="utf-8"))
    body = {"schema": "mosaic.ucm.tss-r039-positive-qualification.v0.1",
        "version": "v0.1", "engineering_revision": "r039", "program_root": program["program_root"],
        "source_denominator_root": program["source_denominator_root"], "suite_root": suite["suite_root"],
        "test_ids": list(TEST_IDS), "test_count": len(TEST_IDS),
        "test_id_set_root": hashlib.sha256(canonical(list(TEST_IDS))).hexdigest(),
        "realization_count": suite["realization_count"], "matrix_cell_count": suite["matrix_cell_count"],
        "status": "PASS_BUILDER_POSITIVE_STATIC", "operator_tier1_executed": False,
        "adversarial_cases_executed": 0, **BOUNDARY}
    result = {**body, "qualification_root": hashlib.sha256(canonical(body)).hexdigest()}
    args.out.parent.mkdir(parents=True, exist_ok=True); args.out.write_bytes(canonical(result) + b"\n")
    print(json.dumps({"status": "PASS", "qualification_root": result["qualification_root"],
                      "test_count": len(TEST_IDS), **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__": raise SystemExit(main())
