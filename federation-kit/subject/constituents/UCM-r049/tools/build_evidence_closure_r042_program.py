#!/usr/bin/env python3
"""Build or check the r042 evidence-closure successor program."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program" / "evidence-closure-r042"
REVIEW = ROOT / "review" / "r041-independent-return"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}

FILES = (
    "README.md", "docs/PIPPI-PROGRAM-GRAPH.md", "docs/PIPPI-TYPED-REVIEW-PROGRAM.md",
    "docs/TEMPORAL-STATE-SYSTEMS.md", "src/ucm/review_evidence.py",
    "src/ucm/program_graph.py", "src/ucm/typed_review.py", "src/ucm/temporal_state.py",
    "src/ucm/pippi_dashboard.py", "src/ucm/system.py", "src/ucm/capabilities.py",
    "src/ucm/profiles.py", "src/ucm/pippi_cli.py", "src/ucm/pippi_adaptive.py",
    "src/ucm/pippi_constitution.py", "tests/test_evidence_closure_r042.py",
    "tests/test_program_graph.py", "tests/test_typed_review.py", "tests/test_temporal_state.py",
    "tests/test_release_artifacts.py", "tests/test_public_release_qualification.py",
    "tools/build_evidence_closure_r042_program.py", "tools/build_evidence_closure_r042_campaign.py",
    "tools/run_evidence_closure_r042_tier1.py", "tools/build_evidence_closure_r042_operator_kit.py",
    "tools/run_public_release_qualification.py", "tools/build_release.py",
    "tools/build_pippi_cold_boot.py", "tools/release_common.py",
    "review/r041-independent-return/REPORT.md", "review/r041-independent-return/FINDINGS.json",
    "review/r041-independent-return/RECOMPUTE.json",
    "review/r041-independent-return/REVIEWER-EVIDENCE-r041.zip",
)

CASES = (
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_catalog_derives_builder_independence_and_exact_receipt_checks",
     "Receipt-derived referents", "Every check and evidence root resolves from a complete exact record; assurance is derived."),
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_typed_review_refuses_wrong_evidence_and_insufficient_independence",
     "Independence-aware saturation", "Wrong evidence and insufficient independence refuse before saturation."),
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_program_graph_closed_case_resolves_catalog_check_and_root",
     "Program Graph closure", "A CLOSED case resolves its exact check, subject, evidence root, and receipt."),
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_tss_pass_cells_have_invariant_specific_executable_evidence",
     "TSS direct matrix", "Every demonstrated matrix cell runs a distinct invariant-specific executable check."),
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_cold_boot_skill_selection_refuses_cache_artifacts",
     "Cold-boot source purity", "Python cache and bytecode artifacts cannot enter the cold boot."),
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_sdk_inputs_are_declared_source_or_exact_release_metadata",
     "SDK source purity", "The SDK is assembled only from declared source and two exact release metadata records."),
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_program_closure_ids_are_publicly_discoverable",
     "Qualification discovery", "Every r042 acceptance check is a discoverable unittest in the public qualification."),
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_operator_runner_binds_subject_receipt_and_case_denominator",
     "Court subject binding", "The operator court binds the final source root, qualification receipt, and complete case denominator."),
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_r041_review_return_is_preserved_as_predecessor_only",
     "Predecessor review custody", "The r041 review return is byte-exact custody and cannot satisfy an r042 closure referent."),
    ("test_evidence_closure_r042.EvidenceClosureR042Tests.test_dashboard_requires_catalog_bound_recomputation",
     "Dashboard exact recomputation", "The dashboard recomputes Typed Review through the exact evidence catalog."),
)


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def seal(body: dict, field: str) -> dict:
    return {**body, field: hashlib.sha256(canonical(body)).hexdigest()}


def source_names() -> tuple[str, ...]:
    names = set(FILES)
    for package in (ROOT / "src" / "uclop", ROOT / "src" / "ucm"):
        names.update(path.relative_to(ROOT).as_posix() for path in package.rglob("*.py")
                     if path.is_file() and not path.is_symlink()
                     and "__pycache__" not in path.parts)
    return tuple(sorted(names))


def build() -> dict[str, dict]:
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "src"))
    from ucm.pippi_work_units import build_acceptance_case, build_work_selection

    predecessor = json.loads((ROOT / "program/program-review-r041/PROGRAM.json").read_text(encoding="utf-8"))
    members = []
    for name in source_names():
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise SystemExit("EVIDENCE_CLOSURE_R042_INPUT_MISSING_OR_ALIAS:" + name)
        raw = path.read_bytes()
        members.append({"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
    denominator = seal({
        "schema": "mosaic.ucm.evidence-closure-r042-source-denominator.v0.1",
        "predecessor_program_root": predecessor["program_root"],
        "members": members, "member_count": len(members),
        "scope": "EXACT_R042_EVIDENCE_AND_PACKAGING_CLOSURE",
        "generated_program_outputs_excluded": True, **BOUNDARY,
    }, "source_denominator_root")
    review_rows = []
    for path in sorted(REVIEW.iterdir(), key=lambda item: item.name):
        raw = path.read_bytes()
        review_rows.append({"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
                            "sha256": hashlib.sha256(raw).hexdigest()})
    review_custody = seal({
        "schema": "mosaic.ucm.r041-review-return-custody.v0.1",
        "subject_revision": "r041", "role": "FROZEN_PREDECESSOR_REVIEW_RETURN",
        "satisfies_r042_acceptance_case": False, "members": review_rows,
        "member_count": len(review_rows), **BOUNDARY,
    }, "review_custody_root")
    payload: dict[str, dict] = {"SOURCE-DENOMINATOR.json": denominator,
                               "PREDECESSOR-REVIEW-CUSTODY.json": review_custody}
    entries = []
    for index, (check_id, title, statement) in enumerate(CASES, 1):
        identifier = f"ECR042-{index:02d}"
        requirement = seal({
            "schema": "mosaic.ucm.evidence-closure-r042-requirement.v0.1",
            "requirement_id": identifier, "title": title, "requirement": statement,
            "predecessor_program_root": predecessor["program_root"],
            "source_denominator_root": denominator["source_denominator_root"],
            "direct_closure_check_id": check_id, "status": "CONSTRUCTION_SELECTION_ONLY",
            "acceptance_case_closed": False, "effect_authorized": False, **BOUNDARY,
        }, "requirement_root")
        case = build_acceptance_case(
            acceptance_case_id=identifier, subject_root=predecessor["program_root"],
            requirement_root=requirement["requirement_root"], verification_surface=check_id,
            expected_result_code="PASS", current_status="UNMET")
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
        "schema": "mosaic.ucm.evidence-closure-r042-work-inventory.v0.1",
        "program_id": "UCM_EVIDENCE_CLOSURE_R042", "version": "v0.1",
        "engineering_revision": "r042", "predecessor_revision": "r041",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "selections": entries, "acceptance_case_count": len(entries),
        "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
        "effect_authorized": False, **BOUNDARY,
    }, "inventory_root")
    payload["WORK-SELECTION-INVENTORY.json"] = inventory
    payload["PROGRAM.json"] = seal({
        "schema": "mosaic.ucm.evidence-closure-r042-program.v0.1",
        "program_id": "UCM_EVIDENCE_CLOSURE_R042", "version": "v0.1",
        "engineering_revision": "r042", "predecessor_revision": "r041",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "predecessor_review_custody_root": review_custody["review_custody_root"],
        "inventory_root": inventory["inventory_root"], "case_count": len(entries),
        "direct_closure_check_ids": [row[0] for row in CASES],
        "qualification_binding_status": "PENDING_FINAL_SOURCE_QUALIFICATION",
        "operator_tier1_status": "NOT_RUN_BY_BUILDER",
        "independent_review_status": "NOT_PERFORMED",
        "publication_authorized": False, "status": "CONSTRUCTION_SELECTION_ONLY",
        "acceptance_case_closed": False, "effect_authorized": False, **BOUNDARY,
    }, "program_root")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(); payload = build()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for old in OUT.glob("*.json"):
            old.unlink()
        for name, value in sorted(payload.items()):
            (OUT / name).write_bytes(canonical(value) + b"\n")
    else:
        if {path.name for path in OUT.glob("*.json")} != set(payload):
            raise SystemExit("EVIDENCE_CLOSURE_R042_RECORD_SET_DRIFT")
        for name, value in sorted(payload.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("EVIDENCE_CLOSURE_R042_RECORD_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "program_root": payload["PROGRAM.json"]["program_root"], "case_count": len(CASES),
        "adversarial_cases_executed": 0, **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
