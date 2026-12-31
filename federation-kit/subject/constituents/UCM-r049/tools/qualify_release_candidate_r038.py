#!/usr/bin/env python3
"""Run cache-free positive/static qualification for the r038 release candidate."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from release_common import verify_public_source


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "dist/UCM-r038-RELEASE-CANDIDATE-POSITIVE.json"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
TEST_IDS = (
    "tests.test_pippi_windows_staging_resilience.WindowsStagingResilienceTests.test_generated_adapter_contract_matches_exact_sources",
    "tests.test_pippi_windows_staging_resilience.WindowsStagingResilienceTests.test_optional_pack_is_built_in_but_not_selected_by_default",
    "tests.test_pippi_windows_staging_resilience.WindowsStagingResilienceTests.test_probe_uses_workspace_temp_cleans_up_and_redacts_errors",
    "tests.test_pippi_windows_staging_resilience.WindowsStagingResilienceTests.test_release_and_cold_boot_builders_carry_the_adapter",
    "tests.test_pippi_cold_boot.PippiColdBootTests.test_deterministic_cold_boot_and_nested_runtime_verification",
    "tests.test_pippi_release_packaging.PippiReleasePackagingTests.test_runtime_builder_carries_complete_pippi_install_boundary",
    "tests.test_pippi_release_packaging.PippiReleasePackagingTests.test_installer_requires_exact_runtime_verification_and_immutable_revision",
    "tests.test_pippi_portfolio.PippiPortfolioTests.test_installer_targets_manifest_revision_and_preserves_global_data_by_default",
    "tests.test_public_release_qualification.PublicReleaseQualificationTests.test_refresh_preserves_exact_frozen_predecessor",
    "tests.test_public_release_qualification.PublicReleaseQualificationTests.test_final_identity_removes_unresolvable_predecessor_maturity_pins",
    "tests.test_requalification_scope.RequalificationScopeTests.test_packaging_only_change_retains_runtime_and_effect_claims",
    "tests.test_requalification_scope.RequalificationScopeTests.test_validator_change_revalidates_raw_evidence_without_replaying_effect",
    "tests.test_requalification_scope.RequalificationScopeTests.test_two_consumer_demonstration_is_exact_and_non_authorizing",
    "tests.test_requalification_scope.RequalificationScopeTests.test_stale_or_unknown_effect_evidence_never_retains_or_replays",
)
CHECKS = {
    "R038RC.ADAPTER": TEST_IDS[0], "R038RC.PACK": TEST_IDS[1],
    "R038RC.PROBE": TEST_IDS[2], "R038RC.PACKAGING": TEST_IDS[4],
    "R038RC.LINEAGE": TEST_IDS[8], "R038RC.INSTALLER": TEST_IDS[7],
    "R038RC.EVIDENCE_SCOPE": TEST_IDS[10],
    "R038RC.NO_EFFECT_REPLAY": TEST_IDS[13],
    "R038RC.SECOND_CONSUMER": TEST_IDS[12],
}


def canonical(value: object) -> bytes:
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
                        "PYTHONPATH": str(ROOT / "src") + os.pathsep + str(ROOT),
                        "TMP": str(args.scratch), "TEMP": str(args.scratch)})
    run = subprocess.run([sys.executable, "-B", "-m", "unittest", *TEST_IDS],
                         cwd=ROOT, env=environment, capture_output=True, text=True)
    if run.returncode:
        raise SystemExit("R038_RC_POSITIVE_QUALIFICATION_FAILED\n" + run.stdout + run.stderr)
    subject = verify_public_source(ROOT)
    source_root = subject["source_manifest"]["root"]
    identity_root = subject["release_identity"]["root"]
    witness_paths = [
        ROOT / "evidence/r038-requalification/WINDOWS-NATIVE-WITNESS.json",
        ROOT / "evidence/r038-requalification/WSL-NATIVE-WITNESS.json",
    ]
    witnesses = [json.loads(path.read_text(encoding="utf-8")) for path in witness_paths]
    gate = json.loads((ROOT / "evidence/r038-requalification/PORTABILITY-GATE.json")
                      .read_text(encoding="utf-8"))
    if ({row.get("leg_id") for row in witnesses} != {"WINDOWS_NATIVE", "WSL_NATIVE"}
            or any(row.get("status") != "PASS" or row.get("source_root") != source_root
                   for row in witnesses)
            or gate.get("status") != "PASS_PORTABLE"
            or gate.get("portable_claim_allowed") is not True
            or gate.get("witness_roots") != [row["witness_root"] for row in witnesses]):
        raise SystemExit("R038_RC_PORTABILITY_EVIDENCE_MISMATCH")
    program = json.loads((ROOT / "program/release-candidate-r038/PROGRAM.json")
                         .read_text(encoding="utf-8"))
    body = {
        "schema": "mosaic.ucm.r038-release-candidate-positive-qualification.v0.1",
        "version": "v0.1", "engineering_revision": "r038",
        "program_root": program["program_root"],
        "source_denominator_root": program["source_denominator_root"],
        "source_manifest_root": source_root,
        "release_identity_root": identity_root,
        "portability_gate_root": gate["portability_gate_root"],
        "portability_witness_roots": [row["witness_root"] for row in witnesses],
        "portability_status": gate["status"],
        "python_implementation": sys.implementation.name,
        "python_version": ".".join(map(str, sys.version_info[:3])),
        "test_ids": list(TEST_IDS), "test_count": len(TEST_IDS),
        "test_id_set_root": hashlib.sha256(canonical(list(TEST_IDS))).hexdigest(),
        "acceptance_checks": CHECKS, "acceptance_check_count": len(CHECKS),
        "status": "PASS_BUILDER_POSITIVE_STATIC", "operator_tier1_executed": False,
        "adversarial_cases_executed": 0, "independent_review_status": "NOT_PERFORMED",
        "execution_authorized": False, **BOUNDARY,
    }
    result = {**body, "qualification_root": hashlib.sha256(canonical(body)).hexdigest()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(canonical(result) + b"\n")
    print(json.dumps({"status": "PASS", "test_count": len(TEST_IDS),
                      "qualification_root": result["qualification_root"],
                      "out": str(args.out), **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
