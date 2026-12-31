#!/usr/bin/env python3
"""Run the exact focused r044 qualification without claiming full release."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "program/practice-closure-r044"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
sys.path.insert(0, str(ROOT / "tools"))
from build_practice_closure_r044_program import CASES, canonical

ADMISSION_CHECK = (
    "test_practice_closure_r044.PracticeClosureR044Tests."
    "test_projection_status_coherence_practice_is_typed_and_historically_grounded"
)
TEST_IDS = tuple(sorted([row[0] for row in CASES] + [ADMISSION_CHECK]))
INVOCATION_IDS = tuple("tests." + value for value in TEST_IDS)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_denominator(record, root_field):
    body = {key: value for key, value in record.items() if key != root_field}
    if sha(canonical(body)) != record.get(root_field):
        raise SystemExit("PRACTICE_R044_DENOMINATOR_ROOT_INVALID:" + root_field)
    if record.get("member_count") != len(record.get("members", [])):
        raise SystemExit("PRACTICE_R044_DENOMINATOR_COUNT_INVALID:" + root_field)
    seen = set()
    for row in record["members"]:
        name = PurePosixPath(row["path"])
        if name.is_absolute() or ".." in name.parts or name.as_posix() in seen:
            raise SystemExit("PRACTICE_R044_DENOMINATOR_PATH_INVALID")
        seen.add(name.as_posix()); raw = ROOT.joinpath(*name.parts).read_bytes()
        if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
            raise SystemExit("PRACTICE_R044_DENOMINATOR_MEMBER_DRIFT:" + name.as_posix())


def run(label, argv, environment):
    completed = subprocess.run(argv, cwd=ROOT, env=environment,
                               capture_output=True, text=True)
    return {"label": label, "exit_code": completed.returncode,
            "stdout_sha256": sha(completed.stdout.encode("utf-8")),
            "stderr_sha256": sha(completed.stderr.encode("utf-8"))}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path,
        default=ROOT / "evidence/practice-closure-r044/FOCUSED-QUALIFICATION.json")
    args = parser.parse_args(argv)
    subject = load(PROGRAM / "SUBJECT-DENOMINATOR.json")
    dependency = load(PROGRAM / "DEPENDENCY-DENOMINATOR.json")
    verify_denominator(subject, "subject_denominator_root")
    verify_denominator(dependency, "dependency_denominator_root")
    if dependency.get("subject_denominator_root") != subject["subject_denominator_root"]:
        raise SystemExit("PRACTICE_R044_DENOMINATOR_BINDING_INVALID")
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(ROOT / "src")
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    checks = [
        run("program-check", [sys.executable, "tools/build_practice_closure_r044_program.py", "--check"], environment),
        run("generated-contract-check", [sys.executable, "tools/check_active_generated_contracts.py"], environment),
    ]
    test = run("focused-unittest", [sys.executable, "-m", "unittest", "-q", *INVOCATION_IDS], environment)
    status = "PASS" if test["exit_code"] == 0 and all(row["exit_code"] == 0 for row in checks) else "FAIL"
    body = {
        "schema": "mosaic.ucm.focused-qualification.v0.1",
        "version": "v0.1", "engineering_revision": "r044", "status": status,
        "subject_denominator_root": subject["subject_denominator_root"],
        "dependency_denominator_root": dependency["dependency_denominator_root"],
        "full_release_qualification": False,
        "test_count": len(TEST_IDS), "failures": 0 if status == "PASS" else 1,
        "errors": 0, "skips": 0, "test_ids": list(TEST_IDS),
        "test_result": test, "generator_checks": checks,
        "python": {"implementation": sys.implementation.name,
                   "major": sys.version_info.major, "minor": sys.version_info.minor},
        "adversarial_cases_executed": 0, "execution_authorized": False,
        **BOUNDARY,
    }
    receipt = {**body, "qualification_root": sha(canonical(body))}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(canonical(receipt) + b"\n")
    print(json.dumps({"status": status, "qualification_root": receipt["qualification_root"],
        "subject_root": subject["subject_denominator_root"], "tests": len(TEST_IDS),
        **BOUNDARY}, sort_keys=True))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
