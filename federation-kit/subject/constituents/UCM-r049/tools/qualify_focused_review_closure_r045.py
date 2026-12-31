#!/usr/bin/env python3
"""Run deterministic focused r045 qualification and separate diagnostics."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "program/focused-review-closure-r045"
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(1, str(ROOT / "tools"))

from build_focused_review_closure_r045_program import CASES, canonical
from ucm.focused_qualification import (build_focused_diagnostics,
                                       build_focused_qualification,
                                       verify_focused_denominator)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def observe(observation_id, argv, environment):
    started = time.perf_counter_ns()
    completed = subprocess.run(argv, cwd=ROOT, env=environment,
                               capture_output=True, text=True)
    elapsed_ms = max(0, (time.perf_counter_ns() - started) // 1_000_000)
    return completed, {
        "observation_id": observation_id,
        "exit_code": completed.returncode,
        "stdout_sha256": hashlib.sha256(completed.stdout.encode("utf-8")).hexdigest(),
        "stderr_sha256": hashlib.sha256(completed.stderr.encode("utf-8")).hexdigest(),
        "elapsed_ms": elapsed_ms,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-subject-root", required=True)
    parser.add_argument("--expected-dependency-root", required=True)
    parser.add_argument("--out", type=Path,
        default=ROOT / "evidence/focused-review-closure-r045/FOCUSED-QUALIFICATION.json")
    parser.add_argument("--diagnostics-out", type=Path,
        default=ROOT / "evidence/focused-review-closure-r045/FOCUSED-DIAGNOSTICS.json")
    args = parser.parse_args(argv)
    subject = load(PROGRAM / "SUBJECT-DENOMINATOR.json")
    dependency = load(PROGRAM / "DEPENDENCY-DENOMINATOR.json")
    verify_focused_denominator(
        tree_root=ROOT, record=subject, root_field="subject_denominator_root",
        expected_root=args.expected_subject_root, required_paths=[])
    verify_focused_denominator(
        tree_root=ROOT, record=dependency, root_field="dependency_denominator_root",
        expected_root=args.expected_dependency_root,
        required_paths=dependency["required_runner_paths"])
    if dependency.get("subject_denominator_root") != subject["subject_denominator_root"]:
        raise SystemExit("FOCUSED_R045_DENOMINATOR_BINDING_INVALID")
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(ROOT / "src")
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    diagnostics = []
    program_result, observed = observe(
        "program-check",
        [sys.executable, "-B", "tools/build_focused_review_closure_r045_program.py", "--check"],
        environment)
    diagnostics.append(observed)
    checks = [{"check_id": "program-check",
               "result_code": "PASS" if program_result.returncode == 0 else "FAIL"}]
    test_outcomes = []
    for test_id, _title in CASES:
        result, observed = observe(
            "test:" + test_id,
            [sys.executable, "-B", "-m", "unittest", "-q", "tests." + test_id],
            environment)
        diagnostics.append(observed)
        test_outcomes.append({"test_id": test_id,
                              "outcome": "PASS" if result.returncode == 0 else "FAIL"})
    receipt = build_focused_qualification(
        version="v0.1", engineering_revision="r045",
        subject_denominator_root=subject["subject_denominator_root"],
        dependency_denominator_root=dependency["dependency_denominator_root"],
        test_outcomes=sorted(test_outcomes, key=lambda row: row["test_id"]),
        generator_checks=checks)
    diagnostic = build_focused_diagnostics(
        qualification_root=receipt["qualification_root"],
        observations=sorted(diagnostics, key=lambda row: row["observation_id"]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.diagnostics_out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(canonical(receipt) + b"\n")
    args.diagnostics_out.write_bytes(canonical(diagnostic) + b"\n")
    print(json.dumps({"status": receipt["status"],
        "qualification_root": receipt["qualification_root"],
        "diagnostic_root": diagnostic["diagnostic_root"],
        "subject_root": subject["subject_denominator_root"],
        "test_count": len(test_outcomes),
        "standing": "INFORMATION_ONLY", "authority_effect": "NONE",
        "real_a5": False, "g0": "CLOSED"}, sort_keys=True))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
