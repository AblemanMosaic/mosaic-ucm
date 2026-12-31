#!/usr/bin/env python3
"""Run the cache-free positive/static r038 predecessor-turn qualification."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "dist/UCM-r038-PIPPI-TURN-REPLAY-POSITIVE.json"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
TEST_IDS = (
    "tests.test_pippi_turn_replay.PippiTurnReplayTests.test_exact_predecessor_validates_and_history_is_append_only",
    "tests.test_pippi_turn_replay.PippiTurnReplayTests.test_additive_replay_preserves_opening_and_adds_current_context",
    "tests.test_pippi_turn_replay.PippiTurnReplayTests.test_migrated_report_requires_replay_as_evidence",
    "tests.test_pippi_turn_replay.PippiTurnReplayTests.test_migrated_report_and_common_bundle_are_exact",
    "tests.test_pippi_turn_replay.PippiTurnReplayTests.test_hub_preserves_legacy_custody_but_requires_replay_for_new_submission",
    "tests.test_pippi_turn_replay.PippiTurnReplayTests.test_public_abi_exposes_history_replay_and_migrated_report",
    "tests.test_pippi_turn_replay.PippiTurnReplayTests.test_documentation_and_skill_name_the_replay_boundary",
    "tests.test_pippi_adaptive.PippiAdaptiveTests.test_interface_registry_is_complete",
    "tests.test_public_surface.PublicSurfaceTests.test_capabilities_are_closed_and_non_authorizing",
)
CHECKS = {
    "R038.PREDECESSOR": TEST_IDS[0], "R038.ADDITIVE": TEST_IDS[1],
    "R038.NO_REPLAY": TEST_IDS[1], "R038.REPORT": TEST_IDS[3],
    "R038.ABI": TEST_IDS[5], "R038.GUIDANCE": TEST_IDS[6],
    "R038.STATEFUL": TEST_IDS[4],
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ)
    environment.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
                        "PYTHONPATH": str(ROOT / "src"), "TMP": str(args.scratch),
                        "TEMP": str(args.scratch)})
    run = subprocess.run([sys.executable, "-B", "-m", "unittest", *TEST_IDS],
                         cwd=ROOT, env=environment, capture_output=True, text=True)
    if run.returncode:
        raise SystemExit("R038_POSITIVE_QUALIFICATION_FAILED\n" + run.stdout + run.stderr)
    program = json.loads((ROOT / "program/pippi-turn-replay-r038/PROGRAM.json")
                         .read_text(encoding="utf-8"))
    body = {"schema": "mosaic.ucm.pippi-turn-replay-positive-qualification.v0.1",
        "version": "v0.1", "engineering_revision": "r038",
        "program_root": program["program_root"],
        "source_denominator_root": program["source_denominator_root"],
        "python_implementation": sys.implementation.name,
        "python_version": ".".join(map(str, sys.version_info[:3])),
        "test_ids": list(TEST_IDS), "test_count": len(TEST_IDS),
        "test_id_set_root": hashlib.sha256(canonical(list(TEST_IDS))).hexdigest(),
        "acceptance_checks": CHECKS, "acceptance_check_count": len(CHECKS),
        "status": "PASS_BUILDER_POSITIVE_STATIC", "operator_tier1_executed": False,
        "adversarial_cases_executed": 0, "independent_review_status": "NOT_PERFORMED",
        "execution_authorized": False, **BOUNDARY}
    result = {**body, "qualification_root": hashlib.sha256(canonical(body)).hexdigest()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(canonical(result) + b"\n")
    print(json.dumps({"status": "PASS", "test_count": len(TEST_IDS),
        "qualification_root": result["qualification_root"], "out": str(args.out),
        **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
