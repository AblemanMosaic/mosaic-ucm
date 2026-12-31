"""External anchor set for Program Graph and Typed Review consumers."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from uclop.canonical import exact_keys, require, require_root, root

from .pippi_global import BOUNDARY


SCHEMA = "mosaic.ucm.review-closure-anchors.v0.1"


def build_review_closure_anchors(*, subject_root: str, qualification_root: str,
                                 evidence_catalog_root: str,
                                 evidence_source_roots: list[str],
                                 review_plan_root: str, program_graph_root: str,
                                 program_status_root: str) -> dict[str, Any]:
    roots = sorted(set(require_root(value) for value in evidence_source_roots))
    require(bool(roots), "REVIEW_ANCHOR_SOURCE_ROOTS_REQUIRED")
    body = {
        "schema": SCHEMA,
        "subject_root": require_root(subject_root),
        "qualification_root": require_root(qualification_root),
        "evidence_catalog_root": require_root(evidence_catalog_root),
        "evidence_source_roots": roots,
        "review_plan_root": require_root(review_plan_root),
        "program_graph_root": require_root(program_graph_root),
        "program_status_root": require_root(program_status_root),
        **BOUNDARY,
    }
    return {**body, "anchor_root": root(body)}


def validate_review_closure_anchors(value: Any, *, expected_anchor_root: str) -> dict[str, Any]:
    item = exact_keys(value, {
        "schema", "subject_root", "qualification_root", "evidence_catalog_root",
        "evidence_source_roots", "review_plan_root", "program_graph_root",
        "program_status_root", "standing", "authority_effect", "real_a5", "g0",
        "anchor_root",
    })
    require(item["schema"] == SCHEMA
            and item["anchor_root"] == require_root(expected_anchor_root)
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "REVIEW_ANCHOR_SET_INVALID")
    rebuilt = build_review_closure_anchors(
        subject_root=item["subject_root"], qualification_root=item["qualification_root"],
        evidence_catalog_root=item["evidence_catalog_root"],
        evidence_source_roots=item["evidence_source_roots"],
        review_plan_root=item["review_plan_root"],
        program_graph_root=item["program_graph_root"],
        program_status_root=item["program_status_root"])
    require(rebuilt == item, "REVIEW_ANCHOR_SET_INVALID")
    return deepcopy(item)
