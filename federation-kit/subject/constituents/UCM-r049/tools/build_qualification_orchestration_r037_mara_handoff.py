#!/usr/bin/env python3
"""Build or check the deterministic r037 MARA adoption handoff."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))

from ucm.artifacts import deterministic_zip, verify_deterministic_zip  # noqa: E402


SCHEMA = "mosaic.ucm.qualification-orchestration-mara-adoption.v0.1"
ROLE = "UCM_QUALIFICATION_ORCHESTRATION_MARA_ADOPTION"
DEFAULT_OUT = ROOT / "dist/UCM-r037-QUALIFICATION-ORCHESTRATION-MARA-ADOPTION.zip"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
MARA_ANCHORS = {
    "source_file": "src/mosaic_recordist/qualification_control.py",
    "source_file_sha256": "9fea4739119f6736bd5ded24a4ca9342d7a772bc040207a9da68e1f00104a32e",
    "cli_file": "tools/mara_qualification_control.py",
    "cli_file_sha256": "30701114017d710f7414c0e6295b31428973e947d4c7880b33c911ffcd3d5883",
    "source_root": "c7ca72d73f5a78c5445a198a50d263f80c8a8e9daf4420011281a0d0e2660f06",
    "collection_root": "9fee4e3779a3a9b40942e4f85a271d0e55dcdd91c391172a69fd383aebfa034c",
    "terminal_root": "8697b4ced19e72b4dded9e7e5fdd86664cdebaeedfcc820bd625d5461f77fde2",
    "pippi_inspection_root": "2268c35ba6e4d9d914c32183dff39366e7cd5b422a5a86fcc6c9f456cdc8bdc3",
    "candidate_assessment_sha256": "fca3307d756ca6cad1371ebc1313600c02c5203fced0e3881cc1ca28a8fa891b",
}
FILES = (
    "README.md", "AGENT-ACCESS.md", "VERIFY.py",
    "docs/QUALIFICATION-ORCHESTRATION.md", "docs/CAPABILITY-SURFACES.md",
    "skill/ucm-pippi-mediated-agent/SKILL.md",
    "skill/ucm-pippi-mediated-agent/references/process-governance.md",
    "skill/ucm-pippi-mediated-agent/references/records-and-surfaces.md",
    "spec/ABI-STABILITY.json", "spec/PIPPI-ADAPTIVE-COLD-BOOT-CONTRACT.json",
    "spec/PIPPI-CAPABILITY-SURFACE-REGISTRY.json",
    "spec/PIPPI-CONSTITUTIONAL-STANDARDS-ATLAS.json",
    "spec/PIPPI-MEDIATION-LIBRARY.json", "spec/PIPPI-PIPELINE-MODEL.json",
    "spec/product-profiles/PROFILE-REGISTRY.json", "spec/ucm-system-registry.json",
    "src/ucm/qualification_orchestration.py", "src/ucm/capabilities.py",
    "src/ucm/cli.py", "src/ucm/profiles.py", "src/ucm/system.py",
    "src/ucm/amcas_parity.py", "src/ucm/pippi_adaptive.py",
    "src/ucm/pippi_constitution.py", "tests/test_qualification_orchestration.py",
    "tools/build_qualification_orchestration_r037_program.py",
    "tools/qualify_qualification_orchestration_r037.py",
)


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def seal(body: dict[str, object], field: str) -> dict[str, object]:
    return {**body, field: hashlib.sha256(canonical(body)).hexdigest()}


def adoption_record() -> dict[str, object]:
    program = json.loads((ROOT / "program/qualification-orchestration-r037/PROGRAM.json")
                         .read_text(encoding="utf-8"))
    qualification = json.loads(
        (ROOT / "dist/UCM-r037-QUALIFICATION-ORCHESTRATION-POSITIVE.json")
        .read_text(encoding="utf-8"))
    body: dict[str, object] = {
        "schema": "mosaic.ucm.qualification-orchestration-mara-adoption-record.v0.1",
        "version": "v0.1", "engineering_revision": "r037",
        "candidate_status": "ACCEPTED_AS_UCM_CANDIDATE_NOT_CANONICAL",
        "mara_anchors": MARA_ANCHORS,
        "ucm_program_root": program["program_root"],
        "ucm_source_denominator_root": program["source_denominator_root"],
        "ucm_positive_qualification_root": qualification["qualification_root"],
        "ucm_positive_test_count": qualification["test_count"],
        "surface_migration": [
            {"mara_surface": "BUILD_QUALIFICATION_RUN_CONTRACT",
             "ucm_surface": "BUILD_QUALIFICATION_RUN_CONTRACT"},
            {"mara_surface": "BUILD_QUALIFICATION_RUN_LEASE",
             "ucm_surface": "BUILD_QUALIFICATION_RUN_LEASE",
             "required_change": "USE_SIGNED_ACQUISITION_AND_TERMINAL_RECEIPTS"},
            {"mara_surface": "BUILD_QUALIFICATION_CASE_RESULT",
             "ucm_surface": "BUILD_QUALIFICATION_CASE_RESULT",
             "required_change": "IMPORT_DOMAIN_SEPARATED_PINNED_VALIDATOR_VERDICT"},
            {"mara_surface": "EVALUATE_QUALIFICATION_RUN",
             "ucm_surface": "EVALUATE_QUALIFICATION_RUN"},
            {"mara_surface": "SEAL_QUALIFICATION_RESULT",
             "ucm_surface": "SEAL_QUALIFICATION_RESULT"},
            {"mara_surface": "PREPARE_QUALIFICATION_CAMPAIGN_ADVANCE",
             "ucm_surface": "PREPARE_QUALIFICATION_CAMPAIGN_ADVANCE",
             "required_change": "BIND_SIGNED_RELEASE_AND_EXACT_FIXTURE_RESTORATION"},
        ],
        "compatibility_adapter": {
            "status": "PERMITTED_DURING_MIGRATION",
            "rule": "MARA_MAY_PROJECT_LOCAL_REQUESTS_TO_NEUTRAL_UCM_RECORDS_BUT_MUST_NOT_FORK_SEMANTICS",
        },
        "effect_boundary": {
            "runner_owner": "MARA_OR_AOK_SELECTED_EXTERNAL_PROVIDER",
            "effect_path": "UCM_OPERATIONAL_GATEWAY_G1_G2_G3",
            "ucm_surfaces_execute_effects": False,
        },
        "live_campaign": {
            "acceptance_case": "AC17_REAEQ_LIVE_QUALIFICATION",
            "status": "HELD_PENDING_EXACT_HARDWARE_LEASE_AND_ACTUAL_RUN",
            "prior_terminal_receipt_is_not_live_execution_authority": True,
        },
        "operator_tier1_status": "NOT_RUN_BY_BUILDER",
        "independent_review_status": "NOT_PERFORMED",
        "publication_authorized": False,
        **BOUNDARY,
    }
    return seal(body, "adoption_root")


def start_here(adoption: dict[str, object]) -> bytes:
    return (f"""# MARA adoption of UCM qualification orchestration r037

This handoff binds the exact MARA candidate to UCM's neutral six-surface lane.
It is migration material, not permission to run ReaEQ, acquire hardware, close
AC17, publish, or claim independent qualification.

1. Verify the original archive from outside the extraction:
   `python VERIFY.py ARCHIVE.zip --schema {SCHEMA} --role {ROLE}`
2. Read `MARA-ADOPTION.json` and confirm adoption root
   `{adoption['adoption_root']}`.
3. Load the packaged `ucm-pippi-mediated-agent` skill guidance.
4. Keep the current MARA module only as a compatibility adapter while mapping
   its six calls one-for-one to the UCM ABI.
5. Bind every real effect to the existing G1/G2/G3 runner path. The six UCM
   records do not acquire resources or execute cases.
6. Keep AC17 held until the exact hardware lease, actual run, restoration, and
   signed terminal receipt exist.

Standing is INFORMATION_ONLY; authority effect NONE; real A5 false; G0 closed.
""").encode("utf-8")


def build() -> bytes:
    adoption = adoption_record()
    payloads = {name: (ROOT / name).read_bytes() for name in FILES}
    for path in sorted((ROOT / "program/qualification-orchestration-r037").glob("*.json")):
        payloads[f"program/{path.name}"] = path.read_bytes()
    payloads["qualification/POSITIVE-QUALIFICATION.json"] = (
        ROOT / "dist/UCM-r037-QUALIFICATION-ORCHESTRATION-POSITIVE.json").read_bytes()
    payloads["MARA-ADOPTION.json"] = canonical(adoption) + b"\n"
    payloads["START-HERE.md"] = start_here(adoption)
    return deterministic_zip(payloads, schema=SCHEMA, artifact_role=ROLE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    first = build()
    second = build()
    if first != second:
        raise SystemExit("R037_MARA_HANDOFF_NONDETERMINISTIC")
    manifest = verify_deterministic_zip(first, expected_schema=SCHEMA, expected_role=ROLE)
    if args.write:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(first)
    elif not args.out.is_file() or args.out.read_bytes() != first:
        raise SystemExit("R037_MARA_HANDOFF_BYTES_DRIFT")
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
                      "archive": str(args.out), "archive_sha256": hashlib.sha256(first).hexdigest(),
                      "manifest_root": manifest["manifest_root"],
                      "member_count": len(manifest["files"]),
                      "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
