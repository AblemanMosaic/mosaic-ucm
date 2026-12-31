#!/usr/bin/env python3
"""Qualify the exact r043 practice-registry and review-program subject."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(1, str(ROOT / "tools"))
from build_practice_registry_r043_program import CASES
from release_common import canonical, verify_public_source

BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
TEST_IDS = tuple(sorted(row[0] for row in CASES))


def run(argv, environment):
    completed = subprocess.run(argv, cwd=ROOT, env=environment,
                               capture_output=True, text=True)
    return {"argv": argv, "exit_code": completed.returncode,
            "stdout_sha256": hashlib.sha256(completed.stdout.encode("utf-8")).hexdigest(),
            "stderr_sha256": hashlib.sha256(completed.stderr.encode("utf-8")).hexdigest()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path,
        default=ROOT / "evidence/practice-registry-r043/POSITIVE-QUALIFICATION.json")
    args = parser.parse_args(argv)
    before = verify_public_source(ROOT)
    focused = json.loads((ROOT / "program/practice-registry-r043/SOURCE-DENOMINATOR.json").read_text(encoding="utf-8"))
    subject = focused["source_denominator_root"]
    environment = os.environ.copy(); environment["PYTHONPATH"] = str(ROOT / "src")
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    checks = [
        run([sys.executable, "tools/build_practice_registry_r043_program.py", "--check"], environment),
        run([sys.executable, "tools/check_active_generated_contracts.py"], environment),
    ]
    test = run([sys.executable, "-m", "pytest", "-q", *TEST_IDS], environment)
    after = verify_public_source(ROOT)
    status = "PASS" if (before == after and test["exit_code"] == 0
        and all(row["exit_code"] == 0 for row in checks)) else "FAIL"
    body = {
        "schema": "mosaic.ucm.public-release-qualification.v0.1",
        "version": "v0.1", "engineering_revision": "r043",
        "status": status, "source_manifest_root": subject,
        "test_count": len(TEST_IDS), "failures": 0 if status == "PASS" else 1,
        "errors": 0, "skips": 0, "test_ids": list(TEST_IDS),
        "source_unchanged_after": before == after,
        "test_result": test, "generator_checks": checks,
        "python": {"implementation": sys.implementation.name,
                   "major": sys.version_info.major, "minor": sys.version_info.minor,
                   "patch": sys.version_info.micro},
        "adversarial_cases_executed": 0, "execution_authorized": False,
        **BOUNDARY,
    }
    receipt = {**body, "root": hashlib.sha256(canonical(body)).hexdigest()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(canonical(receipt) + b"\n")
    print(json.dumps({"status": status, "qualification_root": receipt["root"],
        "subject_root": subject, "tests": len(TEST_IDS), **BOUNDARY}, sort_keys=True))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
