#!/usr/bin/env python3
"""Build or check the r043 Constitutional Practice Registry work program."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program" / "practice-registry-r043"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}

CASES = (
    ("tests/test_practice_registry_r043.py::test_registry_is_telemetry_free_content_addressed_and_typed",
     "Registry custody", "The registry is content-addressed, typed, local, and telemetry-free."),
    ("tests/test_practice_registry_r043.py::test_search_is_deterministic_and_injects_exact_context",
     "Retrieval and context", "Retrieval is deterministic and binds non-authorizing response context."),
    ("tests/test_practice_registry_r043.py::test_boundary_scanner_finds_known_bad_and_leaves_clean_code_clean",
     "Boundary candidates", "Known signatures are surfaced conservatively without claiming proof."),
    ("tests/test_practice_registry_r043.py::test_practice_evaluation_and_review_template_are_bounded",
     "Review projection", "Practice evaluation and review templates remain bounded and non-closing."),
    ("tests/test_practice_registry_r043.py::test_rederived_catalog_refuses_resealed_status_and_independence_laundering",
     "Evidence rederivation", "Catalog consumers rebuild from exact receipts and refuse resealed laundering."),
    ("tests/test_practice_registry_r043.py::test_practice_registry_public_abi_matches_direct_builder",
     "Public ABI parity", "The public surface equals the direct deterministic builder."),
    ("tests/test_practice_registry_r043.py::test_agent_skills_bind_practices_review_graph_and_machinery_crystallization",
     "Agent skill parity", "Packaged skills bind practice retrieval, Program Graph, Typed Review, and machinery crystallization."),
    ("tests/test_program_graph.py::test_program_graph_projects_ready_work_and_never_authorizes",
     "Roadmap projection", "The r043 roadmap projects eligible work without granting authority."),
    ("tests/test_typed_review.py::test_typed_review_saturates_only_after_declared_quiet_window",
     "Typed review saturation", "Review saturation requires complete obligations and the declared quiet window."),
    ("tests/test_r035_closure.py::R035ClosureTests::test_active_generated_contracts_match_live_generators",
     "Generated projection parity", "All active generated contracts equal their live semantic sources."),
    ("tests/test_pippi_release_packaging.py::PippiReleasePackagingTests::test_runtime_builder_carries_complete_pippi_install_boundary",
     "Runtime skill boundary", "The runtime carries both P/PPI governance skills and the practice contracts."),
)

FILES = (
    "docs/PIPPI-CONSTITUTIONAL-PRACTICE-REGISTRY.md",
    "skill/ucm-pippi-mediated-agent/SKILL.md",
    "skill/ucm-pippi-mediated-agent/references/constitutional-practice-registry.md",
    "skill/ucm-pippi-mediated-agent/references/program-graph-and-typed-review.md",
    "skill/ucm-pippi-mediated-agent/references/records-and-surfaces.md",
    "skill/ucm-workflow-crystallization/SKILL.md",
    "skill/ucm-workflow-crystallization/references/candidate-record.md",
    "spec/PIPPI-CONSTITUTIONAL-PRACTICE-REGISTRY.json",
    "tests/test_practice_registry_r043.py",
    "tests/test_program_graph.py", "tests/test_typed_review.py",
    "tools/build_practice_registry_r043_program.py",
    "tools/qualify_practice_registry_r043.py",
    "tools/build_practice_registry_r043_campaign.py",
    "tools/build_practice_registry_r043_operator_kit.py",
    "tools/run_practice_registry_r043_tier1.py",
)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def seal(body, field):
    return {**body, field: hashlib.sha256(canonical(body)).hexdigest()}


def source_names():
    names = set(FILES)
    for package in (ROOT / "src/uclop", ROOT / "src/ucm"):
        names.update(path.relative_to(ROOT).as_posix() for path in package.rglob("*.py")
                     if path.is_file() and not path.is_symlink())
    return sorted(names)


def build():
    sys.path.insert(0, str(ROOT / "src"))
    from ucm.pippi_work_units import build_acceptance_case, build_work_selection
    predecessor = json.loads((ROOT / "program/evidence-closure-r042/PROGRAM.json").read_text(encoding="utf-8"))
    members = []
    for name in source_names():
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise SystemExit("PRACTICE_R043_INPUT_MISSING_OR_ALIAS:" + name)
        raw = path.read_bytes()
        members.append({"path": name, "bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest()})
    denominator = seal({
        "schema": "mosaic.ucm.practice-registry-r043-source-denominator.v0.1",
        "predecessor_program_root": predecessor["program_root"],
        "members": members, "member_count": len(members),
        "scope": "R043_PRACTICE_REGISTRY_REVIEW_GRAPH_AND_AGENT_SKILLS",
        "generated_program_outputs_excluded": True, **BOUNDARY,
    }, "source_denominator_root")
    payload = {"SOURCE-DENOMINATOR.json": denominator}
    selections = []
    for index, (check_id, title, requirement_text) in enumerate(CASES, 1):
        case_id = f"CPR043-{index:02d}"
        requirement = seal({
            "schema": "mosaic.ucm.practice-registry-r043-requirement.v0.1",
            "requirement_id": case_id, "title": title,
            "requirement": requirement_text,
            "source_denominator_root": denominator["source_denominator_root"],
            "direct_closure_check_id": check_id,
            "acceptance_case_closed": False, "effect_authorized": False,
            **BOUNDARY,
        }, "requirement_root")
        case = build_acceptance_case(
            acceptance_case_id=case_id, subject_root=denominator["source_denominator_root"],
            requirement_root=requirement["requirement_root"],
            verification_surface=check_id, expected_result_code="PASS",
            current_status="UNMET")
        selection = build_work_selection(
            acceptance_case=case, work_class="DIRECT_ACCEPTANCE_CLOSURE",
            direct_closure_check_id=check_id, infrastructure_block=None)
        payload[f"{case_id}-REQUIREMENT.json"] = requirement
        payload[f"{case_id}-ACCEPTANCE-CASE.json"] = case
        payload[f"{case_id}-WORK-SELECTION.json"] = selection
        selections.append({"acceptance_case_id": case_id,
            "acceptance_case_root": case["acceptance_case_root"],
            "work_selection_root": selection["work_selection_root"],
            "direct_closure_check_id": check_id})
    inventory = seal({
        "schema": "mosaic.ucm.practice-registry-r043-work-inventory.v0.1",
        "program_id": "UCM_PRACTICE_REGISTRY_R043", "version": "v0.1",
        "engineering_revision": "r043", "predecessor_revision": "r042",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "selections": selections, "acceptance_case_count": len(selections),
        "status": "CONSTRUCTION_SELECTION_ONLY", "acceptance_case_closed": False,
        "effect_authorized": False, **BOUNDARY,
    }, "inventory_root")
    payload["WORK-SELECTION-INVENTORY.json"] = inventory
    payload["PROGRAM.json"] = seal({
        "schema": "mosaic.ucm.practice-registry-r043-program.v0.1",
        "program_id": "UCM_PRACTICE_REGISTRY_R043", "version": "v0.1",
        "engineering_revision": "r043", "predecessor_revision": "r042",
        "predecessor_program_root": predecessor["program_root"],
        "source_denominator_root": denominator["source_denominator_root"],
        "inventory_root": inventory["inventory_root"], "case_count": len(selections),
        "direct_closure_check_ids": [row[0] for row in CASES],
        "operator_tier1_status": "NOT_RUN_BY_BUILDER",
        "independent_review_status": "NOT_PERFORMED",
        "publication_authorized": False, "status": "CONSTRUCTION_SELECTION_ONLY",
        "acceptance_case_closed": False, "effect_authorized": False, **BOUNDARY,
    }, "program_root")
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(); payload = build()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, value in sorted(payload.items()):
            (OUT / name).write_bytes(canonical(value) + b"\n")
    else:
        if {path.name for path in OUT.glob("*.json")} != set(payload):
            raise SystemExit("PRACTICE_R043_RECORD_SET_DRIFT")
        for name, value in sorted(payload.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("PRACTICE_R043_RECORD_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "program_root": payload["PROGRAM.json"]["program_root"],
        "case_count": len(CASES), **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
