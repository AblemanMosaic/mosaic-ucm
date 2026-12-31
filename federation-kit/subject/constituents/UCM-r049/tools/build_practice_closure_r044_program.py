#!/usr/bin/env python3
"""Build/check the bounded r044 practice and evidence closure program."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program" / "practice-closure-r044"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}

CASES = (
    ("test_practice_closure_r044.PracticeClosureR044Tests.test_external_anchor_set_refuses_coordinated_receipt_catalog_graph_swap",
     "External closure anchors",
     "A coordinated receipt, catalog, and graph swap cannot satisfy independently pinned closure anchors."),
    ("test_practice_closure_r044.PracticeClosureR044Tests.test_focused_receipt_is_rederived_and_never_claims_full_release",
     "Focused qualification boundary",
     "The focused receipt has its own schema, complete dependency denominator, and no full-release claim."),
    ("test_practice_closure_r044.PracticeClosureR044Tests.test_operator_controls_verify_real_custody_and_exact_refusal_code",
     "Behavioral court controls",
     "Court controls verify real custody and require the exact expected refusal code."),
    ("test_practice_closure_r044.PracticeClosureR044Tests.test_operator_bytecode_residue_is_directly_observed_and_refused",
     "Bytecode-free exact operator envelope",
     "Subject imports cannot mutate a previously verified exact operator envelope with Python bytecode residue."),
    ("test_practice_closure_r044.PracticeClosureR044Tests.test_program_status_keeps_axes_separate_and_successors_append_only",
     "Projection status coherence",
     "Construction, operator, independent-review, release, publication, and goal status remain separate and append-only."),
)

SUBJECT_FILES = (
    "docs/PIPPI-CONSTITUTIONAL-PRACTICE-REGISTRY.md",
    "skill/ucm-pippi-mediated-agent/SKILL.md",
    "skill/ucm-pippi-mediated-agent/references/constitutional-practice-registry.md",
    "skill/ucm-pippi-mediated-agent/references/program-graph-and-typed-review.md",
    "skill/ucm-workflow-crystallization/SKILL.md",
    "skill/ucm-workflow-crystallization/references/candidate-record.md",
    "spec/PIPPI-CONSTITUTIONAL-PRACTICE-REGISTRY.json",
    "tests/test_practice_closure_r044.py",
)

DEPENDENCY_FILES = (
    "tools/build_practice_closure_r044_program.py",
    "tools/qualify_practice_closure_r044.py",
    "tools/build_practice_closure_r044_campaign.py",
    "tools/build_practice_closure_r044_operator_kit.py",
    "tools/run_practice_closure_r044_tier1.py",
    "program/practice-registry-r043/PROGRAM.json",
)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def seal(body, field):
    return {**body, field: hashlib.sha256(canonical(body)).hexdigest()}


def rows(names):
    result = []
    for name in sorted(set(names)):
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise SystemExit("PRACTICE_R044_INPUT_MISSING_OR_ALIAS:" + name)
        raw = path.read_bytes()
        result.append({"path": name, "bytes": len(raw),
                       "sha256": hashlib.sha256(raw).hexdigest()})
    return result


def source_names():
    names = set(SUBJECT_FILES)
    for package in (ROOT / "src/uclop", ROOT / "src/ucm"):
        names.update(path.relative_to(ROOT).as_posix() for path in package.rglob("*.py")
                     if path.is_file() and not path.is_symlink()
                     and "__pycache__" not in path.parts)
    return sorted(names)


def build():
    sys.path.insert(0, str(ROOT / "src"))
    from ucm.pippi_work_units import build_acceptance_case, build_work_selection
    predecessor = json.loads((ROOT / "program/practice-registry-r043/PROGRAM.json").read_text(encoding="utf-8"))
    subject_members = rows(source_names())
    dependency_members = rows(sorted(set(source_names()) | set(DEPENDENCY_FILES)))
    subject = seal({
        "schema": "mosaic.ucm.practice-closure-r044-subject-denominator.v0.1",
        "predecessor_program_root": predecessor["program_root"],
        "members": subject_members, "member_count": len(subject_members),
        "scope": "R044_PRACTICE_EVIDENCE_STATUS_AND_COURT_CLOSURE",
        "generated_program_outputs_excluded": True, **BOUNDARY,
    }, "subject_denominator_root")
    dependency = seal({
        "schema": "mosaic.ucm.practice-closure-r044-dependency-denominator.v0.1",
        "subject_denominator_root": subject["subject_denominator_root"],
        "members": dependency_members, "member_count": len(dependency_members),
        "includes_all_focused_runner_inputs": True, **BOUNDARY,
    }, "dependency_denominator_root")
    payload = {"SUBJECT-DENOMINATOR.json": subject,
               "DEPENDENCY-DENOMINATOR.json": dependency}
    selections = []
    for index, (check_id, title, statement) in enumerate(CASES, 1):
        case_id = f"PCR044-{index:02d}"
        requirement = seal({
            "schema": "mosaic.ucm.practice-closure-r044-requirement.v0.1",
            "requirement_id": case_id, "title": title, "requirement": statement,
            "subject_denominator_root": subject["subject_denominator_root"],
            "dependency_denominator_root": dependency["dependency_denominator_root"],
            "direct_closure_check_id": check_id,
            "construction_acceptance_case_closed": False,
            "overall_goal_closed": False, "effect_authorized": False, **BOUNDARY,
        }, "requirement_root")
        case = build_acceptance_case(
            acceptance_case_id=case_id, subject_root=subject["subject_denominator_root"],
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
    candidate = seal({
        "schema": "mosaic.ucm.workflow-machinery-candidate.v0.1",
        "candidate_id": "PROJECTION_STATUS_COHERENCE",
        "trigger": "REPEATED_FAILURE",
        "scope": {"work_unit_root": "DECLARED_UNBOUND", "turn_root": "DECLARED_UNBOUND",
                  "members": []},
        "acceptance_case": {"acceptance_case_root": selections[-1]["acceptance_case_root"],
            "direct_closure_check_id": CASES[-1][0],
            "blocked_by_missing_shared_capability": True,
            "diagnostic_evidence_root": hashlib.sha256(b"R42-02+R43-04").hexdigest()},
        "semantic_model": {"objective": "Keep governed status projections coherent without collapsing distinct axes.",
            "inputs": ["program", "graph", "review", "operator", "release"],
            "outputs": ["rooted multi-axis status", "successor status"],
            "states": ["ACTIVE", "HELD", "CLOSED"],
            "transitions": ["APPEND_SUCCESSOR_STATUS"], "effect_classes": [],
            "authority_ceiling": "NONE", "evidence_types": ["cross-projection recomputation"],
            "failure_and_recovery": ["refuse contradictory same-axis values"],
            "application_specific_elements": []},
        "existing_surface_search": {"registry_roots": [], "matched_surface_ids": [],
                                    "result": "NONE_FOUND"},
        "classification": "UCM_CANDIDATE",
        "promotion": {"status": "ADMITTED_BY_USER", "stable_semantic_identity": True,
            "cm1_cm2_separated": True,
            "second_consumer_evidence_root": hashlib.sha256(b"program+dashboard").hexdigest(),
            "existing_machinery_insufficient": True},
        "disposition": "PROPOSE_CRYSTALLIZATION_WORK_UNIT",
        "next_action": "Exercise the exact r044 projection-status acceptance case.",
        **BOUNDARY,
    }, "candidate_root")
    inventory = seal({
        "schema": "mosaic.ucm.practice-closure-r044-work-inventory.v0.1",
        "program_id": "UCM_PRACTICE_CLOSURE_R044", "version": "v0.1",
        "engineering_revision": "r044", "predecessor_revision": "r043",
        "predecessor_program_root": predecessor["program_root"],
        "subject_denominator_root": subject["subject_denominator_root"],
        "dependency_denominator_root": dependency["dependency_denominator_root"],
        "selections": selections, "acceptance_case_count": len(selections),
        "status": "CONSTRUCTION_ACTIVE", "overall_goal_closed": False,
        "effect_authorized": False, **BOUNDARY,
    }, "inventory_root")
    payload["PROJECTION-STATUS-COHERENCE-CANDIDATE.json"] = candidate
    payload["WORK-SELECTION-INVENTORY.json"] = inventory
    payload["PROGRAM.json"] = seal({
        "schema": "mosaic.ucm.practice-closure-r044-program.v0.1",
        "program_id": "UCM_PRACTICE_CLOSURE_R044", "version": "v0.1",
        "engineering_revision": "r044", "predecessor_revision": "r043",
        "predecessor_program_root": predecessor["program_root"],
        "subject_denominator_root": subject["subject_denominator_root"],
        "dependency_denominator_root": dependency["dependency_denominator_root"],
        "inventory_root": inventory["inventory_root"], "case_count": len(selections),
        "direct_closure_check_ids": [row[0] for row in CASES],
        "construction_status": "ACTIVE", "focused_qualification_status": "NOT_RUN",
        "operator_tier1_status": "NOT_RUN", "independent_review_status": "NOT_PERFORMED",
        "release_qualification_status": "NOT_RUN", "publication_status": "NOT_PROPOSED",
        "overall_goal_status": "ACTIVE", "publication_authorized": False,
        "effect_authorized": False, **BOUNDARY,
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
            raise SystemExit("PRACTICE_R044_RECORD_SET_DRIFT")
        for name, value in sorted(payload.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("PRACTICE_R044_RECORD_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "program_root": payload["PROGRAM.json"]["program_root"],
        "case_count": len(CASES), **BOUNDARY}, sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
