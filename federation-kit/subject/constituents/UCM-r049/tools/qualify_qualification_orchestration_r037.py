#!/usr/bin/env python3
"""Run the cache-free positive/static r037 qualification (not Tier 1)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "program/qualification-orchestration-r037"
DEFAULT_OUT = ROOT / "dist/UCM-r037-QUALIFICATION-ORCHESTRATION-POSITIVE.json"
TESTS = (
    "tests/test_qualification_orchestration.py",
    "tests/test_amcas_parity.py",
    "tests/test_public_surface.py",
    "tests/test_pippi_adaptive.py",
    "tests/test_pippi_constitution.py",
)
CHECKS = {
    "R037.NEUTRAL_LANE": "tests/test_qualification_orchestration.py::QualificationOrchestrationTests::test_second_consumer_and_public_abi_use_the_neutral_surface",
    "R037.SIGNED_VERDICT": "tests/test_qualification_orchestration.py::QualificationOrchestrationTests::test_resealed_caller_outcome_cannot_replace_signed_verdict",
    "R037.SIGNED_LEASE": "tests/test_qualification_orchestration.py::QualificationOrchestrationTests::test_lease_receipts_are_signed_and_policy_bound",
    "R037.DEPENDENCY_GRAPH": "tests/test_qualification_orchestration.py::QualificationOrchestrationTests::test_dependency_graph_exposes_only_ready_cases",
    "R037.UNKNOWN_RECOVERY": "tests/test_qualification_orchestration.py::QualificationOrchestrationTests::test_unknown_mutation_requires_reconciliation_without_redispatch",
    "R037.SEAL_ADVANCE": "tests/test_qualification_orchestration.py::QualificationOrchestrationTests::test_campaign_advance_requires_signed_release_and_restoration",
    "R037.ABI_AMCAS_PIPPI": "tests/test_amcas_parity.py::AmcasParityTests::test_every_active_surface_is_accounted_once",
    "R037.DOCS_SKILL": "tests/test_qualification_orchestration.py::QualificationOrchestrationTests::test_documentation_and_skill_expose_lane_discipline",
}
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ)
    environment.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
                        "PYTHONPATH": str(ROOT / "src"), "TMP": str(args.scratch),
                        "TEMP": str(args.scratch)})
    base = [sys.executable, "-B", "-m", "pytest", *TESTS,
            "--basetemp", str(args.scratch / "pytest")]
    collect = subprocess.run([*base, "--collect-only", "-q"], cwd=ROOT,
                             env=environment, capture_output=True, text=True)
    if collect.returncode:
        raise SystemExit("R037_TEST_COLLECTION_FAILED\n" + collect.stdout + collect.stderr)
    test_ids = sorted(line.strip() for line in collect.stdout.splitlines()
                      if line.startswith("tests/") and "::" in line)
    if not test_ids or not set(CHECKS.values()) <= set(test_ids):
        raise SystemExit("R037_CLOSURE_CHECK_SET_INCOMPLETE")
    run = subprocess.run([*base, "-q"], cwd=ROOT, env=environment,
                         capture_output=True, text=True)
    if run.returncode:
        raise SystemExit("R037_POSITIVE_QUALIFICATION_FAILED\n" + run.stdout + run.stderr)
    program = json.loads((PROGRAM / "PROGRAM.json").read_text(encoding="utf-8"))
    denominator = json.loads((PROGRAM / "SOURCE-DENOMINATOR.json").read_text(encoding="utf-8"))
    body = {
        "schema": "mosaic.ucm.qualification-orchestration-positive-qualification.v0.1",
        "version": "v0.1", "engineering_revision": "r037",
        "program_root": program["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "python_implementation": sys.implementation.name,
        "python_version": ".".join(map(str, sys.version_info[:3])),
        "test_ids": test_ids, "test_count": len(test_ids),
        "test_id_set_root": hashlib.sha256(canonical(test_ids)).hexdigest(),
        "acceptance_checks": CHECKS,
        "acceptance_check_count": len(CHECKS),
        "status": "PASS_BUILDER_POSITIVE_STATIC",
        "operator_tier1_executed": False, "adversarial_cases_executed": 0,
        "independent_review_status": "NOT_PERFORMED",
        "execution_authorized": False, "campaign_advance_authorized": False,
        **BOUNDARY,
    }
    result = {**body, "qualification_root": hashlib.sha256(canonical(body)).hexdigest()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(canonical(result) + b"\n")
    print(json.dumps({"status": "PASS", "test_count": len(test_ids),
                      "qualification_root": result["qualification_root"],
                      "out": str(args.out), **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
