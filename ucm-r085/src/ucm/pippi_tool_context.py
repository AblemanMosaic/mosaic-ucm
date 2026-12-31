"""Deterministic, non-authorizing context attached to agent-facing results."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from uclop.canonical import exact_keys, require, require_root, root, validate_value

from .pippi_global import BOUNDARY


def _identifier(value: Any, code: str) -> str:
    require(type(value) is str and bool(value) and value == value.strip()
            and len(value) <= 192
            and all(ch.isalnum() or ch in "._:-/@+" for ch in value), code)
    return value


def build_tool_response_context(*, surface: str, rule_ids: list[str],
                                reason_codes: list[str], variables: dict[str, Any],
                                context_lines: list[str], source_roots: list[str]) -> dict[str, Any]:
    rules = [_identifier(row, "PIPPI_RESPONSE_CONTEXT_RULE_INVALID") for row in rule_ids]
    reasons = [_identifier(row, "PIPPI_RESPONSE_CONTEXT_REASON_INVALID") for row in reason_codes]
    require(rules == sorted(set(rules)) and reasons == sorted(set(reasons)),
            "PIPPI_RESPONSE_CONTEXT_SET_INVALID")
    require(type(variables) is dict, "PIPPI_RESPONSE_CONTEXT_VARIABLES_INVALID")
    validate_value(variables)
    require(type(context_lines) is list and bool(context_lines)
            and all(type(row) is str and bool(row.strip()) for row in context_lines),
            "PIPPI_RESPONSE_CONTEXT_LINES_INVALID")
    require(len(context_lines) == len(set(context_lines)), "PIPPI_RESPONSE_CONTEXT_LINES_INVALID")
    roots = [require_root(row) for row in source_roots]
    require(roots == sorted(set(roots)) and bool(roots), "PIPPI_RESPONSE_CONTEXT_ROOTS_INVALID")
    body = {
        "schema": "mosaic.ucm.pippi-tool-response-context.v0.1",
        "surface": _identifier(surface, "PIPPI_RESPONSE_CONTEXT_SURFACE_INVALID"),
        "selected_rule_ids": rules,
        "selection_reason_codes": reasons,
        "variables": deepcopy(variables),
        "context_lines": list(context_lines),
        "source_roots": roots,
        "context_is_evidence": False,
        "context_is_authority": False,
        "agent_must_preserve_result_record": True,
        **BOUNDARY,
    }
    return {**body, "response_context_root": root(body)}


def validate_tool_response_context(value: Any, *, expected_response_context_root: str | None = None) -> dict[str, Any]:
    item = exact_keys(value, {"schema", "surface", "selected_rule_ids", "selection_reason_codes",
                              "variables", "context_lines", "source_roots", "context_is_evidence",
                              "context_is_authority", "agent_must_preserve_result_record",
                              "standing", "authority_effect", "real_a5", "g0", "response_context_root"})
    require(item["schema"] == "mosaic.ucm.pippi-tool-response-context.v0.1"
            and item["context_is_evidence"] is False and item["context_is_authority"] is False
            and item["agent_must_preserve_result_record"] is True
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "PIPPI_RESPONSE_CONTEXT_INVALID")
    rebuilt = build_tool_response_context(surface=item["surface"], rule_ids=item["selected_rule_ids"],
        reason_codes=item["selection_reason_codes"], variables=item["variables"],
        context_lines=item["context_lines"], source_roots=item["source_roots"])
    require(item == rebuilt, "PIPPI_RESPONSE_CONTEXT_INVALID")
    if expected_response_context_root is not None:
        require(item["response_context_root"] == require_root(expected_response_context_root),
                "PIPPI_RESPONSE_CONTEXT_EXPECTED_ROOT_MISMATCH")
    return deepcopy(item)
