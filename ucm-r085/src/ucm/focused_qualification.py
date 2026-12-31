"""Deterministic focused-qualification and diagnostic evidence records.

The semantic receipt contains only reproducible outcomes.  Volatile process
observations such as elapsed time and raw console bytes live in a separately
rooted diagnostic record.  Exact transport custody may bind both records, but
the diagnostic record never changes the qualification identity.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path, PurePosixPath
from typing import Any

from uclop.canonical import exact_keys, require, require_root, root

from .pippi_global import BOUNDARY


SEMANTIC_SCHEMA = "mosaic.ucm.focused-qualification.v0.2"
DIAGNOSTIC_SCHEMA = "mosaic.ucm.focused-qualification-diagnostics.v0.1"


def verify_focused_denominator(*, tree_root: Path, record: dict[str, Any],
                               root_field: str, expected_root: str,
                               required_paths: list[str]) -> dict[str, Any]:
    """Verify a closed declared denominator against an external root/read-set."""
    require(type(record) is dict and type(root_field) is str and bool(root_field),
            "FOCUSED_DENOMINATOR_INVALID")
    expected = require_root(expected_root)
    require(record.get(root_field) == expected, "FOCUSED_DENOMINATOR_EXPECTED_ROOT_MISMATCH")
    body = {key: value for key, value in record.items() if key != root_field}
    require(root(body) == expected, "FOCUSED_DENOMINATOR_ROOT_INVALID")
    members = record.get("members")
    require(type(members) is list and record.get("member_count") == len(members),
            "FOCUSED_DENOMINATOR_COUNT_INVALID")
    rows = {}
    base = Path(tree_root).resolve()
    for raw in members:
        item = exact_keys(raw, {"path", "bytes", "sha256"})
        relative = PurePosixPath(item["path"])
        require(not relative.is_absolute() and ".." not in relative.parts
                and relative.as_posix() not in rows,
                "FOCUSED_DENOMINATOR_PATH_INVALID")
        target = base.joinpath(*relative.parts)
        require(target.is_file() and not target.is_symlink(),
                "FOCUSED_DENOMINATOR_MEMBER_MISSING", detail=relative.as_posix())
        payload = target.read_bytes()
        require(type(item["bytes"]) is int and item["bytes"] == len(payload)
                and item["sha256"] == hashlib.sha256(payload).hexdigest(),
                "FOCUSED_DENOMINATOR_MEMBER_DRIFT", detail=relative.as_posix())
        rows[relative.as_posix()] = item
    required = sorted(set(required_paths))
    require(required == required_paths and all(type(row) is str for row in required),
            "FOCUSED_DENOMINATOR_REQUIRED_PATHS_INVALID")
    require(all(row in rows for row in required),
            "FOCUSED_DENOMINATOR_REQUIRED_PATH_MISSING")
    return {"status": "PASS", "denominator_root": expected,
            "member_count": len(rows), "required_path_count": len(required), **BOUNDARY}


def _identifier(value: Any, code: str) -> str:
    require(type(value) is str and bool(value) and value == value.strip()
            and len(value) <= 256
            and all(ch.isalnum() or ch in "._:-/@+" for ch in value), code)
    return value


def _outcome_rows(test_outcomes: list[dict[str, Any]]) -> list[dict[str, str]]:
    require(type(test_outcomes) is list and bool(test_outcomes),
            "FOCUSED_QUALIFICATION_OUTCOMES_REQUIRED")
    rows = []
    for raw in test_outcomes:
        item = exact_keys(raw, {"test_id", "outcome"})
        test_id = _identifier(item["test_id"], "FOCUSED_QUALIFICATION_TEST_ID_INVALID")
        require(item["outcome"] in {"PASS", "FAIL", "ERROR", "SKIP"},
                "FOCUSED_QUALIFICATION_OUTCOME_INVALID")
        rows.append({"test_id": test_id, "outcome": item["outcome"]})
    require(rows == sorted(rows, key=lambda row: row["test_id"])
            and len({row["test_id"] for row in rows}) == len(rows),
            "FOCUSED_QUALIFICATION_OUTCOMES_NOT_CANONICAL")
    return rows


def _check_rows(generator_checks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    require(type(generator_checks) is list, "FOCUSED_QUALIFICATION_CHECKS_INVALID")
    rows = []
    for raw in generator_checks:
        item = exact_keys(raw, {"check_id", "result_code"})
        rows.append({
            "check_id": _identifier(item["check_id"], "FOCUSED_QUALIFICATION_CHECK_ID_INVALID"),
            "result_code": _identifier(item["result_code"], "FOCUSED_QUALIFICATION_RESULT_INVALID"),
        })
    require(rows == sorted(rows, key=lambda row: row["check_id"])
            and len({row["check_id"] for row in rows}) == len(rows),
            "FOCUSED_QUALIFICATION_CHECKS_NOT_CANONICAL")
    return rows


def build_focused_qualification(*, version: str, engineering_revision: str,
                                subject_denominator_root: str,
                                dependency_denominator_root: str,
                                test_outcomes: list[dict[str, Any]],
                                generator_checks: list[dict[str, Any]]) -> dict[str, Any]:
    tests = _outcome_rows(test_outcomes)
    checks = _check_rows(generator_checks)
    failures = sum(row["outcome"] == "FAIL" for row in tests)
    errors = sum(row["outcome"] == "ERROR" for row in tests)
    skips = sum(row["outcome"] == "SKIP" for row in tests)
    passed = all(row["outcome"] == "PASS" for row in tests)
    checks_pass = all(row["result_code"] == "PASS" for row in checks)
    body = {
        "schema": SEMANTIC_SCHEMA,
        "version": _identifier(version, "FOCUSED_QUALIFICATION_VERSION_INVALID"),
        "engineering_revision": _identifier(
            engineering_revision, "FOCUSED_QUALIFICATION_REVISION_INVALID"),
        "status": "PASS" if passed and checks_pass else "FAIL",
        "subject_denominator_root": require_root(subject_denominator_root),
        "dependency_denominator_root": require_root(dependency_denominator_root),
        "full_release_qualification": False,
        "test_count": len(tests),
        "failures": failures,
        "errors": errors,
        "skips": skips,
        "test_outcomes": tests,
        "generator_checks": checks,
        "semantic_fields_exclude_elapsed_time": True,
        "diagnostics_bound_separately": True,
        "adversarial_cases_executed": 0,
        "execution_authorized": False,
        **BOUNDARY,
    }
    return {**body, "qualification_root": root(body)}


def validate_focused_qualification(value: Any, *, expected_qualification_root: str,
                                   expected_subject_root: str,
                                   expected_dependency_root: str) -> dict[str, Any]:
    item = exact_keys(value, {
        "schema", "version", "engineering_revision", "status",
        "subject_denominator_root", "dependency_denominator_root",
        "full_release_qualification", "test_count", "failures", "errors", "skips",
        "test_outcomes", "generator_checks", "semantic_fields_exclude_elapsed_time",
        "diagnostics_bound_separately", "adversarial_cases_executed",
        "execution_authorized", "standing", "authority_effect", "real_a5", "g0",
        "qualification_root",
    })
    require(item["schema"] == SEMANTIC_SCHEMA
            and item["qualification_root"] == require_root(expected_qualification_root)
            and item["subject_denominator_root"] == require_root(expected_subject_root)
            and item["dependency_denominator_root"] == require_root(expected_dependency_root)
            and item["full_release_qualification"] is False
            and item["semantic_fields_exclude_elapsed_time"] is True
            and item["diagnostics_bound_separately"] is True
            and item["execution_authorized"] is False
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "FOCUSED_QUALIFICATION_INVALID")
    rebuilt = build_focused_qualification(
        version=item["version"], engineering_revision=item["engineering_revision"],
        subject_denominator_root=item["subject_denominator_root"],
        dependency_denominator_root=item["dependency_denominator_root"],
        test_outcomes=item["test_outcomes"], generator_checks=item["generator_checks"])
    require(item == rebuilt, "FOCUSED_QUALIFICATION_DERIVATION_MISMATCH")
    return deepcopy(item)


def build_focused_diagnostics(*, qualification_root: str,
                              observations: list[dict[str, Any]]) -> dict[str, Any]:
    require(type(observations) is list, "FOCUSED_DIAGNOSTICS_INVALID")
    rows = []
    for raw in observations:
        item = exact_keys(raw, {"observation_id", "exit_code", "stdout_sha256",
                                "stderr_sha256", "elapsed_ms"})
        require(type(item["exit_code"]) is int and type(item["elapsed_ms"]) is int
                and item["elapsed_ms"] >= 0,
                "FOCUSED_DIAGNOSTIC_OBSERVATION_INVALID")
        rows.append({
            "observation_id": _identifier(
                item["observation_id"], "FOCUSED_DIAGNOSTIC_ID_INVALID"),
            "exit_code": item["exit_code"],
            "stdout_sha256": require_root(item["stdout_sha256"]),
            "stderr_sha256": require_root(item["stderr_sha256"]),
            "elapsed_ms": item["elapsed_ms"],
        })
    require(rows == sorted(rows, key=lambda row: row["observation_id"])
            and len({row["observation_id"] for row in rows}) == len(rows),
            "FOCUSED_DIAGNOSTICS_NOT_CANONICAL")
    body = {
        "schema": DIAGNOSTIC_SCHEMA,
        "qualification_root": require_root(qualification_root),
        "observations": rows,
        "observation_count": len(rows),
        "diagnostics_are_qualification_identity": False,
        **BOUNDARY,
    }
    return {**body, "diagnostic_root": root(body)}


def validate_focused_diagnostics(value: Any, *, expected_diagnostic_root: str,
                                 expected_qualification_root: str) -> dict[str, Any]:
    item = exact_keys(value, {"schema", "qualification_root", "observations",
        "observation_count", "diagnostics_are_qualification_identity", "standing",
        "authority_effect", "real_a5", "g0", "diagnostic_root"})
    require(item["schema"] == DIAGNOSTIC_SCHEMA
            and item["diagnostic_root"] == require_root(expected_diagnostic_root)
            and item["qualification_root"] == require_root(expected_qualification_root)
            and item["diagnostics_are_qualification_identity"] is False
            and item["observation_count"] == len(item["observations"])
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "FOCUSED_DIAGNOSTICS_INVALID")
    rebuilt = build_focused_diagnostics(
        qualification_root=item["qualification_root"], observations=item["observations"])
    require(item == rebuilt, "FOCUSED_DIAGNOSTICS_DERIVATION_MISMATCH")
    return deepcopy(item)
