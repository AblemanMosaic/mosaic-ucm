#!/usr/bin/env python3
"""Build/check the bounded r045 focused-review closure program."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "program/focused-review-closure-r045"
BOUNDARY = {"standing": "INFORMATION_ONLY", "authority_effect": "NONE",
            "real_a5": False, "g0": "CLOSED"}

CASES = (
    ("test_focused_review_closure_r045.FocusedReviewClosureR045Tests.test_dependency_denominator_refuses_resealed_shrink_against_external_root",
     "Complete qualifier dependency closure"),
    ("test_focused_review_closure_r045.FocusedReviewClosureR045Tests.test_timing_changes_diagnostics_but_not_semantic_qualification_root",
     "Deterministic semantic qualification identity"),
    ("test_focused_review_closure_r045.FocusedReviewClosureR045Tests.test_focused_receipt_cannot_launder_itself_as_full_release",
     "Focused qualification cannot claim release standing"),
    ("test_focused_review_closure_r045.FocusedReviewClosureR045Tests.test_program_projection_labels_unanchored_and_refuses_partial_anchors",
     "Program Graph anchor-mode integrity"),
    ("test_focused_review_closure_r045.FocusedReviewClosureR045Tests.test_dashboard_uses_external_anchors_or_labels_informational_projection",
     "Dashboard external-anchor discipline"),
    ("test_focused_review_closure_r045.FocusedReviewClosureR045Tests.test_focused_and_full_release_verdict_axes_are_distinct",
     "Focused and full-release verdict separation"),
    ("test_focused_review_closure_r045.FocusedReviewClosureR045Tests.test_successor_operator_case_records_exact_refusal_codes",
     "Typed successor court case evidence"),
    ("test_focused_review_closure_r045.FocusedReviewClosureR045Tests.test_practice_registry_institutionalizes_semantic_receipt_determinism",
     "Semantic receipt practice admission"),
)

TOOL_FILES = (
    "tools/build_focused_review_closure_r045_program.py",
    "tools/qualify_focused_review_closure_r045.py",
    "tools/build_focused_review_closure_r045_campaign.py",
    "tools/build_focused_review_closure_r045_operator_kit.py",
    "tools/run_focused_review_closure_r045_tier1.py",
)

PREDECESSOR_REVIEW_FILES = (
    "review/r044-focused-return/REPORT.md",
    "review/r044-focused-return/FINDINGS.json",
    "review/r044-focused-return/RECOMPUTE.json",
    "review/r044-focused-return/REVIEWER-EVIDENCE-r044-FOCUSED.zip",
)

# These are runtime inputs to the program and campaign builders, not merely
# lineage documentation.  They therefore belong to the consumer dependency
# closure even though they are outside the r045 subject denominator.
PREDECESSOR_PROGRAM_FILES = (
    "program/practice-closure-r044/PROGRAM.json",
    "campaign/practice-closure-r044/PROGRAM-GRAPH.json",
    "campaign/practice-closure-r044/PROGRAM-STATUS.json",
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
            raise SystemExit("FOCUSED_R045_INPUT_MISSING_OR_ALIAS:" + name)
        raw = path.read_bytes()
        result.append({"path": name, "bytes": len(raw),
                       "sha256": hashlib.sha256(raw).hexdigest()})
    return result


def subject_names():
    names = {
        "docs/PIPPI-DETERMINISTIC-REVIEW-RECEIPTS.md",
        "skill/ucm-pippi-mediated-agent/SKILL.md",
        "skill/ucm-pippi-mediated-agent/references/constitutional-practice-registry.md",
        "skill/ucm-pippi-mediated-agent/references/program-graph-and-typed-review.md",
        "skill/ucm-pippi-mediated-agent/references/review-custody.md",
        "spec/PIPPI-CONSTITUTIONAL-PRACTICE-REGISTRY.json",
        "tests/test_focused_review_closure_r045.py",
    }
    for package in (ROOT / "src/uclop", ROOT / "src/ucm"):
        names.update(path.relative_to(ROOT).as_posix() for path in package.rglob("*.py")
                     if path.is_file() and not path.is_symlink()
                     and "__pycache__" not in path.parts)
    return sorted(names)


def build():
    sys.path.insert(0, str(ROOT / "src"))
    from ucm.pippi_work_units import build_acceptance_case, build_work_selection
    predecessor = json.loads(
        (ROOT / "program/practice-closure-r044/PROGRAM.json").read_text(encoding="utf-8"))
    subject_members = rows(subject_names())
    predecessor_review_members = rows(PREDECESSOR_REVIEW_FILES)
    predecessor_review = seal({
        "schema": "mosaic.ucm.predecessor-review-custody.v0.1",
        "subject_revision": "r044",
        "review_outcome": "INCOMPLETE_REVIEW",
        "finding_ids": ["R44-04", "R44-05", "R44-06"],
        "informational_observation_ids": ["R44-07"],
        "members": predecessor_review_members,
        "member_count": len(predecessor_review_members),
        "authority_granted": False,
        **BOUNDARY,
    }, "predecessor_review_root")
    dependency_members = rows(sorted(set(subject_names()) | set(TOOL_FILES)
                                     | set(PREDECESSOR_REVIEW_FILES)
                                     | set(PREDECESSOR_PROGRAM_FILES)))
    subject = seal({
        "schema": "mosaic.ucm.focused-review-r045-subject-denominator.v0.1",
        "predecessor_program_root": predecessor["program_root"],
        "members": subject_members, "member_count": len(subject_members),
        "scope": "R045_FOCUSED_REVIEW_CLOSURE",
        "generated_program_outputs_excluded": True, **BOUNDARY,
    }, "subject_denominator_root")
    dependency = seal({
        "schema": "mosaic.ucm.focused-review-r045-dependency-denominator.v0.1",
        "subject_denominator_root": subject["subject_denominator_root"],
        "members": dependency_members, "member_count": len(dependency_members),
        "required_runner_paths": sorted(set(TOOL_FILES) | set(PREDECESSOR_PROGRAM_FILES)),
        "predecessor_review_root": predecessor_review["predecessor_review_root"],
        "includes_all_focused_runner_inputs": True, **BOUNDARY,
    }, "dependency_denominator_root")
    payload = {"SUBJECT-DENOMINATOR.json": subject,
               "DEPENDENCY-DENOMINATOR.json": dependency,
               "PREDECESSOR-REVIEW-CUSTODY.json": predecessor_review}
    selections = []
    for index, (check_id, title) in enumerate(CASES, 1):
        case_id = f"FRC045-{index:02d}"
        requirement = seal({
            "schema": "mosaic.ucm.focused-review-r045-requirement.v0.1",
            "requirement_id": case_id, "title": title,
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
    inventory = seal({
        "schema": "mosaic.ucm.focused-review-r045-work-inventory.v0.1",
        "program_id": "UCM_FOCUSED_REVIEW_CLOSURE_R045", "version": "v0.1",
        "engineering_revision": "r045", "predecessor_revision": "r044",
        "predecessor_program_root": predecessor["program_root"],
        "subject_denominator_root": subject["subject_denominator_root"],
        "dependency_denominator_root": dependency["dependency_denominator_root"],
        "predecessor_review_root": predecessor_review["predecessor_review_root"],
        "selections": selections, "acceptance_case_count": len(selections),
        "status": "CONSTRUCTION_ACTIVE", "overall_goal_closed": False,
        "effect_authorized": False, **BOUNDARY,
    }, "inventory_root")
    payload["WORK-SELECTION-INVENTORY.json"] = inventory
    payload["PROGRAM.json"] = seal({
        "schema": "mosaic.ucm.focused-review-r045-program.v0.1",
        "program_id": "UCM_FOCUSED_REVIEW_CLOSURE_R045", "version": "v0.1",
        "engineering_revision": "r045", "predecessor_revision": "r044",
        "predecessor_program_root": predecessor["program_root"],
        "subject_denominator_root": subject["subject_denominator_root"],
        "dependency_denominator_root": dependency["dependency_denominator_root"],
        "inventory_root": inventory["inventory_root"], "case_count": len(selections),
        "direct_closure_check_ids": [row[0] for row in CASES],
        "focused_verdict_status": "NOT_RUN",
        "full_release_verdict_status": "NOT_IN_DENOMINATOR",
        "operator_tier1_status": "NOT_RUN",
        "independent_review_status": "NOT_PERFORMED",
        "publication_status": "NOT_PROPOSED", "overall_goal_status": "ACTIVE",
        "publication_authorized": False, "effect_authorized": False, **BOUNDARY,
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
            raise SystemExit("FOCUSED_R045_RECORD_SET_DRIFT")
        for name, value in sorted(payload.items()):
            if (OUT / name).read_bytes() != canonical(value) + b"\n":
                raise SystemExit("FOCUSED_R045_RECORD_BYTES_DRIFT:" + name)
    print(json.dumps({"status": "PASS", "mode": "WRITE" if args.write else "CHECK",
        "program_root": payload["PROGRAM.json"]["program_root"],
        "case_count": len(CASES), **BOUNDARY}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
