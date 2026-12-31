"""Coherent, append-only status projections for governed programs.

Status is intentionally multi-axis.  A construction PASS cannot be projected
as operator, independent-review, release, publication, or overall-goal
closure.  Later observations are represented by a successor record rather
than an edit to retained history.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from uclop.canonical import exact_keys, require, require_root, root

from .pippi_global import BOUNDARY


STATUS_SCHEMA = "mosaic.ucm.pippi-program-status.v0.1"
AXES = (
    "construction", "focused_qualification", "operator_tier1",
    "independent_review", "release_qualification", "publication",
    "overall_goal",
)
VALUES = {
    "construction": {"NOT_STARTED", "ACTIVE", "PASS", "HOLD"},
    "focused_qualification": {"NOT_RUN", "PASS", "FAIL"},
    "operator_tier1": {"NOT_RUN", "PASS_USER_RUN", "HOLD_USER_RUN"},
    "independent_review": {"NOT_PERFORMED", "PASS", "HOLD", "INCOMPLETE"},
    "release_qualification": {"NOT_RUN", "PASS", "FAIL"},
    "publication": {"NOT_PROPOSED", "PROPOSED_HELD", "AUTHORIZED", "PUBLISHED"},
    "overall_goal": {"ACTIVE", "HELD", "CLOSED"},
}


def build_program_status(*, program_root: str, subject_root: str,
                         predecessor_status_root: str | None,
                         axes: dict[str, str], evidence_roots: dict[str, list[str]],
                         next_boundary: str) -> dict[str, Any]:
    require(type(axes) is dict and tuple(sorted(axes)) == tuple(sorted(AXES)),
            "PROGRAM_STATUS_AXIS_DENOMINATOR_INVALID")
    require(type(evidence_roots) is dict and set(evidence_roots) == set(AXES),
            "PROGRAM_STATUS_EVIDENCE_DENOMINATOR_INVALID")
    normalized_evidence: dict[str, list[str]] = {}
    for axis in AXES:
        require(axes[axis] in VALUES[axis], "PROGRAM_STATUS_VALUE_INVALID", detail=axis)
        roots = evidence_roots[axis]
        require(type(roots) is list, "PROGRAM_STATUS_EVIDENCE_INVALID", detail=axis)
        normalized_evidence[axis] = sorted(set(require_root(value) for value in roots))
    require(axes["overall_goal"] != "CLOSED" or (
        axes["construction"] == "PASS"
        and axes["focused_qualification"] == "PASS"
        and axes["operator_tier1"] == "PASS_USER_RUN"
        and axes["independent_review"] == "PASS"
        and axes["release_qualification"] == "PASS"
    ), "PROGRAM_STATUS_GOAL_CLOSURE_UNPROVEN")
    require(axes["publication"] not in {"AUTHORIZED", "PUBLISHED"},
            "PROGRAM_STATUS_PUBLICATION_AUTHORITY_FORBIDDEN")
    predecessor = None if predecessor_status_root is None else require_root(predecessor_status_root)
    require(type(next_boundary) is str and bool(next_boundary.strip()),
            "PROGRAM_STATUS_NEXT_BOUNDARY_INVALID")
    body = {
        "schema": STATUS_SCHEMA,
        "program_root": require_root(program_root),
        "subject_root": require_root(subject_root),
        "predecessor_status_root": predecessor,
        "axes": {axis: axes[axis] for axis in AXES},
        "evidence_roots": normalized_evidence,
        "next_boundary": next_boundary,
        "status_is_authority": False,
        **BOUNDARY,
    }
    return {**body, "status_root": root(body)}


def validate_program_status(value: Any, *, expected_status_root: str,
                            expected_program_root: str,
                            expected_subject_root: str) -> dict[str, Any]:
    item = exact_keys(value, {
        "schema", "program_root", "subject_root", "predecessor_status_root",
        "axes", "evidence_roots", "next_boundary", "status_is_authority",
        "standing", "authority_effect", "real_a5", "g0", "status_root",
    })
    require(item["schema"] == STATUS_SCHEMA and item["status_is_authority"] is False
            and item["program_root"] == require_root(expected_program_root)
            and item["subject_root"] == require_root(expected_subject_root)
            and item["status_root"] == require_root(expected_status_root)
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "PROGRAM_STATUS_INVALID")
    rebuilt = build_program_status(
        program_root=item["program_root"], subject_root=item["subject_root"],
        predecessor_status_root=item["predecessor_status_root"], axes=item["axes"],
        evidence_roots=item["evidence_roots"], next_boundary=item["next_boundary"])
    require(rebuilt == item, "PROGRAM_STATUS_INVALID")
    return deepcopy(item)


def validate_status_successor(*, predecessor: dict[str, Any], successor: dict[str, Any],
                              expected_predecessor_root: str,
                              expected_successor_root: str) -> dict[str, Any]:
    prior = validate_program_status(
        predecessor, expected_status_root=expected_predecessor_root,
        expected_program_root=predecessor["program_root"],
        expected_subject_root=predecessor["subject_root"])
    current = validate_program_status(
        successor, expected_status_root=expected_successor_root,
        expected_program_root=prior["program_root"],
        expected_subject_root=prior["subject_root"])
    require(current["predecessor_status_root"] == prior["status_root"],
            "PROGRAM_STATUS_PREDECESSOR_MISMATCH")
    return deepcopy(current)
