#!/usr/bin/env python3
"""Build or check the native P/PPI r040 TSS closure program."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program" / "tss-r040"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}
FILES = (
    "README.md", "docs/TEMPORAL-STATE-SYSTEMS.md",
    "src/uclop/canonical.py", "src/ucm/temporal_state.py", "src/ucm/system.py",
    "src/ucm/capabilities.py", "src/ucm/cli.py", "src/ucm/profiles.py",
    "src/ucm/amcas_parity.py", "src/ucm/pippi_adaptive.py",
    "src/ucm/pippi_constitution.py", "src/ucm/pippi_packs.py",
    "tests/test_temporal_state.py", "tests/test_public_release_qualification.py",
    "tools/build_tss_r040_assets.py", "tools/build_tss_r040_program.py",
    "tools/qualify_tss_r040.py", "tools/run_tss_r040_tier1.py",
    "tools/build_tss_r040_operator_kit.py", "tools/build_tss_r040_review_transport.py",
    "tools/build_common_turn_r035_operator_kit.py",
    "tools/check_active_generated_contracts.py", "tools/build_maturity_evolution_assets.py",
    "tools/build_amcas_parity_program.py", "tools/release_common.py",
    "tools/refresh_release_identity.py", "tools/build_release.py",
    "tools/run_public_release_qualification.py",
    "historical/native-core-r033/WINDOWS-NATIVE-CORE-WITNESS.json",
    "historical/native-core-r033/WSL-NATIVE-CORE-WITNESS.json",
    "spec/TEMPORAL-STATE-CONTRACT.json", "spec/TEMPORAL-STATE-IR.json",
    "examples/temporal-state-systems/PIPPI-COURTHOUSE-WITHDRAWAL.json",
    "examples/temporal-state-systems/TRANSACTIONAL-CONDITIONAL-WRITE.json",
    "examples/temporal-state-systems/ARCHIVE-BASE-SUFFIX.json",
    "examples/temporal-state-systems/DEMONSTRATION-SUITE.json",
    "spec/amcas-baseline/AMCAS-ELEMENT-REGISTRY.json",
    "spec/amcas-baseline/UCM-COVERAGE-REGISTRY.json",
    "spec/amcas-baseline/AMCAS-UCM-PARITY-CONTRACT.json",
    "spec/amcas-baseline/elements/TEMPORAL_STATE.json",
    "integration/amcas-parity/AMCAS-UCM-PARITY-RESULT.json",
    "docs/ACTIVE-SURFACE-GUIDE.md",
    "completions/ucm.bash", "completions/ucm.zsh", "completions/ucm.fish",
    "completions/ucm.ps1",
)
CASES = (
    ("R040.MATRIX", "Honest invariant matrix",
     "Every invariant-realization cell is rooted and classified as demonstrated, external, or not applicable."),
    ("R040.SNAPSHOT", "Base projection is not authority",
     "Archive reconstruction re-derives the base from exact history and validates suffix readers."),
    ("R040.CAUSAL", "Exact causal denominator",
     "Causal cuts bind an independently supplied stream scope and distinguish unresolved from in-flight dependencies."),
    ("R040.REPLAY", "Reader and reducer contract",
     "Only implemented replay modes pass and every historical event form is bound to its exact reader contract."),
    ("R040.TRANSITION", "Complete conditional read set",
     "Stale heads, absence predicates, and range predicates participate in conditional transition decisions."),
    ("R040.AMCAS", "AMCAS boundary honesty",
     "Temporal State remains partial while external CCP, Gateway, correspondence, and archive obligations are open."),
    ("R040.GENERATED", "Active generated-surface parity",
     "AMCAS outputs, active surface guide, profiles, ABI, and shell completions regenerate from live source."),
    ("R040.QUALIFICATION", "Hermetic focused qualification",
     "The qualifier binds its own source closure, exact import origins, generated assets, tests, and post-run source state."),
    ("R040.RELEASE", "Standard release closure",
     "The actual consumer checkout verifies through the standard source manifest and release identity path."),
    ("R040.TRANSPORT", "Self-contained review transport",
     "The focused handoff carries every test, builder, receipt, source row, and operator artifact needed to replay it."),
    ("R040.LAUNCHER", "Durable operator terminal outcome",
     "The double-click launcher verifies durable evidence, resolves cleanup, and writes a sealed terminal receipt before PASS."),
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
    predecessor = json.loads((ROOT / "program/tss-r039/PROGRAM.json").read_text(encoding="utf-8"))
    members = []
    for name in sorted(FILES):
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise SystemExit("TSS_R040_INPUT_MISSING_OR_ALIAS:" + name)
        raw = path.read_bytes()
        members.append({"path": name, "bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest()})
    denominator = seal({
        "schema": "mosaic.ucm.tss-r040-source-denominator.v0.1",
        "predecessor_program_root": predecessor["program_root"],
        "members": members, "member_count": len(members),
        "generated_program_outputs_excluded": True,
        "scope": "EXACT_R040_TSS_CLOSURE", **BOUNDARY,
    }, "source_denominator_root")
    payload: dict[str, dict] = {"SOURCE-DENOMINATOR.json": denominator}
    entries = []
    for index, (check_id, title, statement) in enumerate(CASES, 1):
        identifier = f"TSSR040-{index:02d}"
        requirement = seal({
            "schema": "mosaic.ucm.tss-r040-requirement.v0.1",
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
            verification_surface=check_id, expected_result_code="PASS", current_status="UNMET")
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
        "schema": "mosaic.ucm.tss-r040-work-inventory.v0.1",
        "program_id": "UCM_TSS_R040_CLOSURE", "version": "v0.1",
        "engineering_revision": "r040", "predecessor_revision": "r039",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "selections": entries, "acceptance_case_count": len(entries),
        "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
        "effect_authorized": False, **BOUNDARY,
    }, "inventory_root")
    payload["WORK-SELECTION-INVENTORY.json"] = inventory
    payload["PROGRAM.json"] = seal({
        "schema": "mosaic.ucm.tss-r040-program.v0.1",
        "program_id": "UCM_TSS_R040_CLOSURE", "version": "v0.1",
        "engineering_revision": "r040", "predecessor_revision": "r039",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "inventory_root": inventory["inventory_root"], "case_count": len(entries),
        "direct_closure_check_ids": [row[0] for row in CASES],
        "operator_tier1_status": "NOT_RUN_BY_BUILDER",
        "independent_review_status": "NOT_PERFORMED", "publication_authorized": False,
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
            raise SystemExit("TSS_R040_RECORD_SET_DRIFT")
        for name, value in sorted(payload.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("TSS_R040_RECORD_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
                      "program_root": payload["PROGRAM.json"]["program_root"],
                      "case_count": len(CASES), "adversarial_cases_executed": 0,
                      **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
