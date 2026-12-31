#!/usr/bin/env python3
"""Build or check the fixed r038 predecessor-turn replay work program."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program/pippi-turn-replay-r038"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FILES = (
    "README.md", "AGENT-ACCESS.md", "docs/PIPPI-TURN-MIGRATION.md",
    "docs/CAPABILITY-SURFACES.md", "skill/ucm-pippi-mediated-agent/SKILL.md",
    "spec/ABI-STABILITY.json", "spec/PIPPI-ADAPTIVE-COLD-BOOT-CONTRACT.json",
    "spec/PIPPI-CAPABILITY-SURFACE-REGISTRY.json",
    "spec/product-profiles/PROFILE-REGISTRY.json", "spec/ucm-system-registry.json",
    "src/ucm/capabilities.py", "src/ucm/pippi_adaptive.py", "src/ucm/pippi_cli.py",
    "src/ucm/pippi_global.py",
    "src/ucm/pippi_turn_workflow.py", "src/ucm/profiles.py", "src/ucm/system.py",
    "tests/test_pippi_adaptive.py", "tests/test_pippi_turn_replay.py",
    "tests/test_public_surface.py", "tools/build_pippi_turn_replay_r038_program.py",
    "tools/qualify_pippi_turn_replay_r038.py",
    "tools/build_pippi_turn_replay_r038_mara_handoff.py",
)
CASES = (
    ("R038.PREDECESSOR", "Exact predecessor validation",
     "The historical opening validates only against its exact frozen mediation library."),
    ("R038.ADDITIVE", "Additive successor context",
     "A monotonic successor discloses newly required current context without rewriting history."),
    ("R038.NO_REPLAY", "No effect or journal replay",
     "The continuity record proves no opening rewrite, operation redispatch, or journal replay."),
    ("R038.REPORT", "Replay-bound migrated report",
     "Historical reporting requires a passing replay root carried explicitly as evidence."),
    ("R038.ABI", "Public ABI and CLI parity",
     "History, replay, and migrated-report surfaces share the generated registry and profiles."),
    ("R038.GUIDANCE", "Agent continuity guidance",
     "Documentation and skill guidance state the predecessor, hold, and crystallization rules."),
    ("R038.STATEFUL", "Stateful hub continuity",
     "Existing historical custody remains valid while migrated reporting appends once and a new ordinary predecessor report refuses."),
)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def seal(body, field):
    return {**body, field: hashlib.sha256(canonical(body)).hexdigest()}


def build():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "src"))
    from ucm.pippi_work_units import build_acceptance_case, build_work_selection
    predecessor = json.loads((ROOT / "program/qualification-orchestration-r037/PROGRAM.json")
                             .read_text(encoding="utf-8"))
    members = []
    for name in sorted(FILES):
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise SystemExit("R038_PROGRAM_INPUT_MISSING_OR_ALIAS:" + name)
        raw = path.read_bytes()
        members.append({"path": name, "bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest()})
    denominator = seal({
        "schema": "mosaic.ucm.pippi-turn-replay-source-denominator.v0.1",
        "predecessor_program_root": predecessor["program_root"], "members": members,
        "member_count": len(members), "generated_program_outputs_excluded": True,
        "scope": "EXACT_R038_PREDECESSOR_TURN_REPLAY_IMPLEMENTATION",
        **BOUNDARY}, "source_denominator_root")
    payload = {"SOURCE-DENOMINATOR.json": denominator}
    entries = []
    for index, (check_id, title, statement) in enumerate(CASES, 1):
        identifier = f"R038-{index:02d}"
        requirement = seal({
            "schema": "mosaic.ucm.pippi-turn-replay-requirement.v0.1",
            "requirement_id": identifier, "title": title, "requirement": statement,
            "predecessor_program_root": predecessor["program_root"],
            "source_denominator_root": denominator["source_denominator_root"],
            "direct_closure_check_id": check_id,
            "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
            "effect_authorized": False, **BOUNDARY}, "requirement_root")
        case = build_acceptance_case(acceptance_case_id=identifier,
            subject_root=predecessor["program_root"],
            requirement_root=requirement["requirement_root"],
            verification_surface=check_id, expected_result_code="PASS",
            current_status="UNMET")
        selection = build_work_selection(acceptance_case=case,
            work_class="DIRECT_ACCEPTANCE_CLOSURE", direct_closure_check_id=check_id,
            infrastructure_block=None)
        payload[f"{identifier}-REQUIREMENT.json"] = requirement
        payload[f"{identifier}-ACCEPTANCE-CASE.json"] = case
        payload[f"{identifier}-WORK-SELECTION.json"] = selection
        entries.append({"acceptance_case_id": identifier,
            "acceptance_case_root": case["acceptance_case_root"],
            "work_selection_root": selection["work_selection_root"],
            "direct_closure_check_id": check_id})
    inventory = seal({
        "schema": "mosaic.ucm.pippi-turn-replay-work-inventory.v0.1",
        "program_id": "UCM_R038_PIPPI_TURN_REPLAY", "version": "v0.1",
        "engineering_revision": "r038", "predecessor_revision": "r037",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "selections": entries, "acceptance_case_count": len(entries),
        "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
        "effect_authorized": False, **BOUNDARY}, "inventory_root")
    payload["WORK-SELECTION-INVENTORY.json"] = inventory
    payload["PROGRAM.json"] = seal({
        "schema": "mosaic.ucm.pippi-turn-replay-program.v0.1",
        "program_id": "UCM_R038_PIPPI_TURN_REPLAY", "version": "v0.1",
        "engineering_revision": "r038", "predecessor_revision": "r037",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "inventory_root": inventory["inventory_root"], "case_count": len(entries),
        "direct_closure_check_ids": [row[0] for row in CASES],
        "operator_tier1_status": "NOT_RUN_BY_BUILDER",
        "independent_review_status": "NOT_PERFORMED", "publication_authorized": False,
        "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
        "effect_authorized": False, **BOUNDARY}, "program_root")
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
        for name, value in sorted(payload.items()):
            (OUT / name).write_bytes(canonical(value) + b"\n")
    else:
        actual = {path.relative_to(OUT).as_posix() for path in OUT.glob("*.json")}
        if actual != set(payload):
            raise SystemExit("R038_PROGRAM_RECORD_SET_DRIFT")
        for name, value in sorted(payload.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("R038_PROGRAM_RECORD_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "program_root": payload["PROGRAM.json"]["program_root"],
        "case_count": len(CASES), "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
