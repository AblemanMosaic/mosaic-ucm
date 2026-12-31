#!/usr/bin/env python3
"""Build or check the fixed r037 qualification-orchestration work program."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program/qualification-orchestration-r037"
PREDECESSOR_SOURCE_ROOT = "b3175132e37fe659f8a29eeea1ed73defe8dfe13013fd124f0e660f72900defa"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FILES = (
    "README.md", "AGENT-ACCESS.md", "docs/QUALIFICATION-ORCHESTRATION.md",
    "docs/CAPABILITY-SURFACES.md", "skill/ucm-pippi-mediated-agent/SKILL.md",
    "skill/ucm-pippi-mediated-agent/references/process-governance.md",
    "skill/ucm-pippi-mediated-agent/references/records-and-surfaces.md",
    "spec/ABI-STABILITY.json", "spec/PIPPI-ADAPTIVE-COLD-BOOT-CONTRACT.json",
    "spec/PIPPI-CAPABILITY-SURFACE-REGISTRY.json",
    "spec/PIPPI-CONSTITUTIONAL-STANDARDS-ATLAS.json",
    "spec/PIPPI-MEDIATION-LIBRARY.json", "spec/PIPPI-PIPELINE-MODEL.json",
    "spec/product-profiles/PROFILE-REGISTRY.json", "spec/ucm-system-registry.json",
    "src/ucm/amcas_parity.py", "src/ucm/capabilities.py", "src/ucm/cli.py",
    "src/ucm/pippi_adaptive.py", "src/ucm/pippi_constitution.py",
    "src/ucm/profiles.py", "src/ucm/qualification_orchestration.py",
    "src/ucm/system.py", "tests/test_amcas_parity.py",
    "tests/test_pippi_adaptive.py", "tests/test_pippi_constitution.py", "tests/test_public_surface.py",
    "tests/test_qualification_orchestration.py",
    "tools/build_qualification_orchestration_r037_program.py",
    "tools/build_qualification_orchestration_r037_mara_handoff.py",
    "tools/qualify_qualification_orchestration_r037.py",
)
CASES = (
    ("R037.NEUTRAL_LANE", "Neutral reusable lane",
     "The same neutral UCM contract builder serves MARA and a second unrelated consumer without application-specific schema or authority."),
    ("R037.SIGNED_VERDICT", "Signed validator outcome",
     "A case result is derived only from a domain-separated verdict signed by the exact validator key pinned in the run contract."),
    ("R037.SIGNED_LEASE", "Signed whole-run lease",
     "Lease acquisition is signed by the pinned lease authority and remains bound through restoration and result sealing."),
    ("R037.DEPENDENCY_GRAPH", "Deterministic dependency readiness",
     "The exact ordered denominator and dependency graph expose only ready cases and never silently shrink coverage."),
    ("R037.UNKNOWN_RECOVERY", "Typed unknown recovery",
     "An unknown mutation holds for reconciliation without redispatch while observations and pure recomputation remain distinct paths."),
    ("R037.SEAL_ADVANCE", "Restoration-bound advance",
     "Campaign advance is only a non-authorizing proposal after complete PASS, result seal, signed lease release, and exact fixture restoration."),
    ("R037.ABI_AMCAS_PIPPI", "ABI, AMCAS and Pippi parity",
     "Six active ABI/CLI surfaces, AMCAS test-control coverage, generated profiles, and Pippi lane context share one live registry."),
    ("R037.DOCS_SKILL", "Agent and operator guidance",
     "README, agent access, protocol guide and packaged Pippi skill state the exact loop, claim ceiling, and no-effect boundary."),
)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def seal(body, field):
    return {**body, field: hashlib.sha256(canonical(body)).hexdigest()}


def build():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "src"))
    from ucm.pippi_work_units import (build_acceptance_case, build_work_selection,
                                       validate_acceptance_case)
    members = []
    for name in sorted(FILES):
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise SystemExit("R037_PROGRAM_INPUT_MISSING_OR_ALIAS:" + name)
        raw = path.read_bytes()
        members.append({"path": name, "bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest()})
    denominator = seal({
        "schema": "mosaic.ucm.qualification-orchestration-source-denominator.v0.1",
        "predecessor_source_root": PREDECESSOR_SOURCE_ROOT, "members": members,
        "member_count": len(members), "generated_program_outputs_excluded": True,
        "scope": "EXACT_R037_IMPLEMENTATION_DOCUMENTATION_SKILL_AND_CHECKS",
        **BOUNDARY}, "source_denominator_root")
    payload = {"SOURCE-DENOMINATOR.json": denominator}
    entries = []
    for index, (check_id, title, text) in enumerate(CASES, 1):
        identifier = f"R037-{index:02d}"
        requirement = seal({
            "schema": "mosaic.ucm.qualification-orchestration-requirement.v0.1",
            "requirement_id": identifier, "title": title, "requirement": text,
            "predecessor_source_root": PREDECESSOR_SOURCE_ROOT,
            "source_denominator_root": denominator["source_denominator_root"],
            "direct_closure_check_id": check_id,
            "program_rule": "ONE_ACCEPTANCE_CASE_PER_IMPLEMENTATION_UNIT",
            "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
            "effect_authorized": False, **BOUNDARY}, "requirement_root")
        case = build_acceptance_case(
            acceptance_case_id=identifier, subject_root=PREDECESSOR_SOURCE_ROOT,
            requirement_root=requirement["requirement_root"],
            verification_surface=check_id, expected_result_code="PASS",
            current_status="UNMET")
        validate_acceptance_case(case)
        selection = build_work_selection(
            acceptance_case=case, work_class="DIRECT_ACCEPTANCE_CLOSURE",
            direct_closure_check_id=check_id, infrastructure_block=None)
        payload[f"{identifier}-REQUIREMENT.json"] = requirement
        payload[f"{identifier}-ACCEPTANCE-CASE.json"] = case
        payload[f"{identifier}-WORK-SELECTION.json"] = selection
        entries.append({"acceptance_case_id": identifier,
            "requirement_root": requirement["requirement_root"],
            "acceptance_case_root": case["acceptance_case_root"],
            "work_selection_root": selection["work_selection_root"],
            "direct_closure_check_id": check_id, "acceptance_case_closed": False})
    inventory = seal({
        "schema": "mosaic.ucm.qualification-orchestration-work-inventory.v0.1",
        "program_id": "UCM_R037_QUALIFICATION_ORCHESTRATION",
        "version": "v0.1", "engineering_revision": "r037",
        "predecessor_revision": "r036", "predecessor_source_root": PREDECESSOR_SOURCE_ROOT,
        "source_denominator_root": denominator["source_denominator_root"],
        "selections": entries, "acceptance_case_count": len(entries),
        "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
        "effect_authorized": False, **BOUNDARY}, "inventory_root")
    payload["WORK-SELECTION-INVENTORY.json"] = inventory
    payload["PROGRAM.json"] = seal({
        "schema": "mosaic.ucm.qualification-orchestration-program.v0.1",
        "program_id": "UCM_R037_QUALIFICATION_ORCHESTRATION",
        "version": "v0.1", "engineering_revision": "r037",
        "predecessor_revision": "r036", "predecessor_source_root": PREDECESSOR_SOURCE_ROOT,
        "source_denominator_root": denominator["source_denominator_root"],
        "inventory_root": inventory["inventory_root"], "case_count": len(entries),
        "direct_closure_check_ids": [row["direct_closure_check_id"] for row in entries],
        "acceptance_case_roots": [row["acceptance_case_root"] for row in entries],
        "work_selection_roots": [row["work_selection_root"] for row in entries],
        "operator_tier1_status": "NOT_RUN_BY_BUILDER",
        "independent_review_status": "NOT_PERFORMED",
        "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
        "effect_authorized": False, "publication_authorized": False,
        **BOUNDARY}, "program_root")
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = build()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        unexpected = {path.relative_to(OUT).as_posix() for path in OUT.rglob("*")
                      if path.is_file()} - set(payload)
        if unexpected:
            raise SystemExit("R037_PROGRAM_UNDECLARED_OUTPUT_MEMBER")
        for name, value in sorted(payload.items()):
            (OUT / name).write_bytes(canonical(value) + b"\n")
    else:
        actual = {path.relative_to(OUT).as_posix() for path in OUT.rglob("*")
                  if path.is_file()} if OUT.is_dir() else set()
        if actual != set(payload):
            raise SystemExit("R037_PROGRAM_RECORD_SET_DRIFT")
        for name, value in sorted(payload.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("R037_PROGRAM_RECORD_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE_R037_ONLY" if args.write
                      else "CHECK_READ_ONLY", "program_root": payload["PROGRAM.json"]["program_root"],
                      "inventory_root": payload["WORK-SELECTION-INVENTORY.json"]["inventory_root"],
                      "case_count": len(CASES), "adversarial_cases_executed": 0,
                      **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
