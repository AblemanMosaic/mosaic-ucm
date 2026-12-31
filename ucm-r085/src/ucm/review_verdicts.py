"""Separate verdict axes for focused subjects and full-release subjects."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from uclop.canonical import exact_keys, require, require_root, root

from .pippi_global import BOUNDARY


SCHEMA = "mosaic.ucm.review-verdict-axes.v0.1"


def build_review_verdict_axes(*, focused_subject_root: str,
                              focused_outcome: str,
                              focused_evidence_roots: list[str],
                              full_release_root: str | None,
                              full_release_outcome: str,
                              full_release_evidence_roots: list[str]) -> dict[str, Any]:
    require(focused_outcome in {"PASS", "HOLD_FOR_REPAIR", "INCOMPLETE_REVIEW"},
            "REVIEW_FOCUSED_OUTCOME_INVALID")
    require(full_release_outcome in {
        "PASS", "HOLD_FOR_REPAIR", "INCOMPLETE_REVIEW", "NOT_IN_DENOMINATOR"},
        "REVIEW_RELEASE_OUTCOME_INVALID")
    focused_evidence = sorted(require_root(row) for row in focused_evidence_roots)
    release_evidence = sorted(require_root(row) for row in full_release_evidence_roots)
    require(len(set(focused_evidence)) == len(focused_evidence)
            and len(set(release_evidence)) == len(release_evidence),
            "REVIEW_VERDICT_EVIDENCE_DUPLICATE")
    if full_release_outcome == "NOT_IN_DENOMINATOR":
        require(full_release_root is None and not release_evidence,
                "REVIEW_RELEASE_DENOMINATOR_CONTRADICTION")
    else:
        require(full_release_root is not None, "REVIEW_RELEASE_ROOT_REQUIRED")
    body = {
        "schema": SCHEMA,
        "focused": {
            "subject_root": require_root(focused_subject_root),
            "outcome": focused_outcome,
            "evidence_roots": focused_evidence,
        },
        "full_release": {
            "release_root": None if full_release_root is None else require_root(full_release_root),
            "outcome": full_release_outcome,
            "evidence_roots": release_evidence,
        },
        "focused_outcome_does_not_imply_release_outcome": True,
        "verdict_grants_authority": False,
        **BOUNDARY,
    }
    return {**body, "verdict_root": root(body)}


def validate_review_verdict_axes(value: Any, *, expected_verdict_root: str,
                                 expected_focused_subject_root: str) -> dict[str, Any]:
    item = exact_keys(value, {"schema", "focused", "full_release",
        "focused_outcome_does_not_imply_release_outcome", "verdict_grants_authority",
        "standing", "authority_effect", "real_a5", "g0", "verdict_root"})
    require(item["schema"] == SCHEMA
            and item["verdict_root"] == require_root(expected_verdict_root)
            and item["focused"]["subject_root"] == require_root(expected_focused_subject_root)
            and item["focused_outcome_does_not_imply_release_outcome"] is True
            and item["verdict_grants_authority"] is False
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "REVIEW_VERDICT_AXES_INVALID")
    rebuilt = build_review_verdict_axes(
        focused_subject_root=item["focused"]["subject_root"],
        focused_outcome=item["focused"]["outcome"],
        focused_evidence_roots=item["focused"]["evidence_roots"],
        full_release_root=item["full_release"]["release_root"],
        full_release_outcome=item["full_release"]["outcome"],
        full_release_evidence_roots=item["full_release"]["evidence_roots"])
    require(item == rebuilt, "REVIEW_VERDICT_AXES_DERIVATION_MISMATCH")
    return deepcopy(item)
