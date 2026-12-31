#!/usr/bin/env python3
"""Build or check the r038 release-candidate integration program."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program/release-candidate-r038"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FILES = (
    "README.md", "AGENT-ACCESS.md", "docs/R038-RELEASE-CANDIDATE.md",
    "docs/PIPPI-WINDOWS-STAGING-RESILIENCE.md",
    "skill/pippi-windows-staging-resilience/SKILL.md",
    "skill/pippi-windows-staging-resilience/references/failure-signatures.md",
    "skill/pippi-windows-staging-resilience/scripts/probe_windows_staging.py",
    "skill/ucm-pippi-mediated-agent/SKILL.md",
    "skill/ucm-pippi-mediated-agent/references/portability-determinism.md",
    "spec/PIPPI-WINDOWS-STAGING-RESILIENCE-ADAPTER.json",
    "spec/PIPPI-PACK-REGISTRY.json", "src/ucm/pippi_packs.py",
    "tools/build_pippi_windows_staging_adapter.py",
    "tools/build_pippi_pack_contracts.py", "tools/build_pippi_cold_boot.py",
    "tools/build_release.py", "tools/release_common.py",
    "tools/run_public_release_qualification.py",
    "tools/run_r038_wsl_portability_leg.sh",
    "tools/refresh_release_identity.py",
    "release/PREDECESSOR-r036-RELEASE-IDENTITY.json",
    "release/PREDECESSOR-r036-QUALIFICATION.json",
    "tests/test_pippi_windows_staging_resilience.py",
    "tests/test_pippi_cold_boot.py", "tests/test_pippi_release_packaging.py",
    "tests/test_pippi_portfolio.py", "tests/test_public_release_qualification.py",
    "tools/build_release_candidate_r038_program.py",
    "tools/qualify_release_candidate_r038.py",
    "tools/build_release_candidate_r038_handoff.py",
    "docs/EVIDENCE-SCOPE-AND-REQUALIFICATION.md",
    "docs/GLOSSARY.md", "docs/QUALIFICATION-ORCHESTRATION.md",
    "skill/ucm-pippi-mediated-agent/references/process-governance.md",
    "src/ucm/requalification_scope.py", "src/ucm/capabilities.py",
    "src/ucm/cli.py", "src/ucm/pippi_adaptive.py",
    "src/ucm/pippi_constitution.py", "src/ucm/profiles.py", "src/ucm/system.py",
    "tests/test_requalification_scope.py", "tests/test_pippi_adaptive.py",
    "tests/test_pippi_turn_replay.py", "tests/test_public_surface.py",
    "tools/build_requalification_scope_r038_demo.py",
    "examples/requalification-scope/DEMONSTRATION.json",
    "examples/requalification-scope/MMC-BEFORE-PROFILE.json",
    "examples/requalification-scope/MMC-AFTER-PROFILE.json",
    "examples/requalification-scope/MMC-CLAIM-MAP.json",
    "examples/requalification-scope/MMC-IMPACT.json",
    "examples/requalification-scope/UCM-BEFORE-PROFILE.json",
    "examples/requalification-scope/UCM-AFTER-PROFILE.json",
    "examples/requalification-scope/UCM-CLAIM-MAP.json",
    "examples/requalification-scope/UCM-IMPACT.json",
    "spec/PIPPI-ADAPTIVE-COLD-BOOT-CONTRACT.json",
    "spec/PIPPI-CAPABILITY-SURFACE-REGISTRY.json",
    "spec/PIPPI-CONSTITUTIONAL-STANDARDS-ATLAS.json",
    "spec/PIPPI-MEDIATION-LIBRARY.json", "spec/PIPPI-PIPELINE-MODEL.json",
    "spec/product-profiles/PROFILE-REGISTRY.json", "spec/ucm-system-registry.json",
)
CASES = (
    ("R038RC.ADAPTER", "Exact adapter contract",
     "The diagnostic application adapter is generated from exact sources and grants no authority."),
    ("R038RC.PACK", "Optional pack selection",
     "The built-in adapter remains unselected by default and is included only by the full profile."),
    ("R038RC.PROBE", "Bounded diagnostic probe",
     "Workspace staging is disposable and error text is committed but not disclosed."),
    ("R038RC.PACKAGING", "Runtime and cold-boot closure",
     "The exact skill, adapter contract, and guidance travel in both runtime and portable cold boot."),
    ("R038RC.LINEAGE", "Exact release lineage",
     "The candidate binds the frozen r036 identity and qualification as predecessor records."),
    ("R038RC.INSTALLER", "Manifest-selected immutable revision",
     "The installer derives the immutable local revision from the externally verified runtime manifest."),
    ("R038RC.EVIDENCE_SCOPE", "Complete evidence-scope commitments",
     "Separate component commitments and complete claim dependency closures drive exact requalification dispositions."),
    ("R038RC.NO_EFFECT_REPLAY", "No implicit effect replay",
     "Validator revalidation uses retained raw evidence only when declared, while changed mutation claims remain held for an authorized lane."),
    ("R038RC.SECOND_CONSUMER", "Neutral two-consumer demonstration",
     "The same UCM protocol serves MMC and UCM self-release without application-specific schema or authority."),
)


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def seal(body: dict, field: str) -> dict:
    return {**body, field: hashlib.sha256(canonical(body)).hexdigest()}


def build() -> dict[str, dict]:
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "src"))
    from ucm.pippi_work_units import build_acceptance_case, build_work_selection
    predecessor = json.loads((ROOT / "program/pippi-turn-replay-r038/PROGRAM.json")
                             .read_text(encoding="utf-8"))
    members = []
    for name in sorted(FILES):
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise SystemExit("R038_RC_INPUT_MISSING_OR_ALIAS:" + name)
        raw = path.read_bytes()
        members.append({"path": name, "bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest()})
    denominator = seal({
        "schema": "mosaic.ucm.r038-release-candidate-source-denominator.v0.1",
        "predecessor_program_root": predecessor["program_root"],
        "members": members, "member_count": len(members),
        "generated_program_outputs_excluded": True,
        "scope": "EXACT_R038_RELEASE_CANDIDATE_INTEGRATION", **BOUNDARY,
    }, "source_denominator_root")
    payload: dict[str, dict] = {"SOURCE-DENOMINATOR.json": denominator}
    entries = []
    for index, (check_id, title, statement) in enumerate(CASES, 1):
        identifier = f"R038RC-{index:02d}"
        requirement = seal({
            "schema": "mosaic.ucm.r038-release-candidate-requirement.v0.1",
            "requirement_id": identifier, "title": title, "requirement": statement,
            "predecessor_program_root": predecessor["program_root"],
            "source_denominator_root": denominator["source_denominator_root"],
            "direct_closure_check_id": check_id,
            "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
            "effect_authorized": False, **BOUNDARY,
        }, "requirement_root")
        case = build_acceptance_case(
            acceptance_case_id=identifier, subject_root=predecessor["program_root"],
            requirement_root=requirement["requirement_root"],
            verification_surface=check_id, expected_result_code="PASS",
            current_status="UNMET")
        selection = build_work_selection(
            acceptance_case=case, work_class="DIRECT_ACCEPTANCE_CLOSURE",
            direct_closure_check_id=check_id, infrastructure_block=None)
        payload[f"{identifier}-REQUIREMENT.json"] = requirement
        payload[f"{identifier}-ACCEPTANCE-CASE.json"] = case
        payload[f"{identifier}-WORK-SELECTION.json"] = selection
        entries.append({"acceptance_case_id": identifier,
                        "acceptance_case_root": case["acceptance_case_root"],
                        "work_selection_root": selection["work_selection_root"],
                        "direct_closure_check_id": check_id})
    inventory = seal({
        "schema": "mosaic.ucm.r038-release-candidate-work-inventory.v0.1",
        "program_id": "UCM_R038_RELEASE_CANDIDATE", "version": "v0.1",
        "engineering_revision": "r038", "predecessor_revision": "r038",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "selections": entries, "acceptance_case_count": len(entries),
        "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
        "effect_authorized": False, **BOUNDARY,
    }, "inventory_root")
    payload["WORK-SELECTION-INVENTORY.json"] = inventory
    payload["PROGRAM.json"] = seal({
        "schema": "mosaic.ucm.r038-release-candidate-program.v0.1",
        "program_id": "UCM_R038_RELEASE_CANDIDATE", "version": "v0.1",
        "engineering_revision": "r038", "predecessor_revision": "r038",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "inventory_root": inventory["inventory_root"], "case_count": len(entries),
        "direct_closure_check_ids": [row[0] for row in CASES],
        "operator_tier1_status": "NOT_RUN_BY_BUILDER",
        "independent_review_status": "NOT_PERFORMED",
        "publication_authorized": False,
        "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
        "effect_authorized": False, **BOUNDARY,
    }, "program_root")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = build()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, value in sorted(payload.items()):
            (OUT / name).write_bytes(canonical(value) + b"\n")
    else:
        actual = {path.name for path in OUT.glob("*.json")}
        if actual != set(payload):
            raise SystemExit("R038_RC_RECORD_SET_DRIFT")
        for name, value in sorted(payload.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("R038_RC_RECORD_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
                      "program_root": payload["PROGRAM.json"]["program_root"],
                      "case_count": len(CASES), "adversarial_cases_executed": 0,
                      **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
