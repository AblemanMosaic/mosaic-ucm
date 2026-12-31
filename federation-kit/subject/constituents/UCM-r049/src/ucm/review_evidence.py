"""Exact review-evidence resolution for Program Graph and Typed Review.

The catalog is derived from complete carried receipts.  Callers cannot add a
check label or evidence root independently of the record that establishes it.
The catalog remains information-only and grants no authority.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path
import re
from typing import Any

from uclop.canonical import Refusal, exact_keys, require, require_root, root

from .pippi_global import BOUNDARY


CATALOG_SCHEMA = "mosaic.ucm.review-evidence-catalog.v0.2"
TOOL_RECORD_SCHEMA = "mosaic.ucm.review-tool-check.v0.2"
SUPPORT_RECORD_SCHEMA = "mosaic.ucm.review-evidence-support.v0.1"
SUPPORT_KINDS = {"PRODUCER_ARTIFACT", "COMMAND", "ENVIRONMENT", "SEMANTIC_OUTPUT"}
INDEPENDENCE = {"BUILDER": 0, "OPERATOR": 1, "INDEPENDENT": 2}
_DRIVE_ABSOLUTE = re.compile(r"^[A-Za-z]:[\\/]")
_USER_HOME_SEGMENT = re.compile(r"(?:^|[\\/])(?:Users|home)[\\/]", re.IGNORECASE)


def _string_values(value: Any):
    if type(value) is str:
        yield value
    elif type(value) is dict:
        for key, item in value.items():
            yield from _string_values(key)
            yield from _string_values(item)
    elif type(value) is list:
        for item in value:
            yield from _string_values(item)


def validate_portable_review_semantics(value: Any) -> Any:
    """Refuse host-private paths in records that contribute to semantic roots."""
    for text in _string_values(value):
        require(not _DRIVE_ABSOLUTE.match(text)
                and not _USER_HOME_SEGMENT.search(text)
                and not text.startswith(("\\\\", "//")),
                "REVIEW_EVIDENCE_HOST_PRIVATE_PATH")
    return deepcopy(value)


def portable_review_command_argv(argv: list[Any]) -> list[str]:
    """Project an executed Python command into a host-independent semantic argv."""
    require(type(argv) is list and bool(argv), "REVIEW_EVIDENCE_COMMAND_INVALID")
    values = [str(value) for value in argv]
    projected = ["PYTHON", *values[1:]]
    validate_portable_review_semantics(projected)
    return projected


def portable_review_producer_members(paths: list[Path], *, subject_path: Path) -> list[dict[str, Any]]:
    """Bind producer bytes using paths relative to the exact subject directory."""
    require(type(paths) is list and bool(paths), "REVIEW_EVIDENCE_PRODUCER_INVALID")
    subject = Path(subject_path).resolve()
    rows = []
    for path in sorted({Path(value).resolve() for value in paths},
                       key=lambda value: value.as_posix()):
        try:
            relative = path.relative_to(subject).as_posix()
        except ValueError as error:
            raise Refusal("REVIEW_EVIDENCE_PRODUCER_OUTSIDE_SUBJECT") from error
        raw = path.read_bytes()
        rows.append({"path": relative, "bytes": len(raw),
                     "sha256": hashlib.sha256(raw).hexdigest()})
    validate_portable_review_semantics(rows)
    return rows


def _identifier(value: Any, code: str) -> str:
    require(type(value) is str and bool(value) and value == value.strip()
            and len(value) <= 256
            and all(ch.isalnum() or ch in "._:-/@+" for ch in value), code)
    return value


def _canonical_record_root(record: dict[str, Any], field: str, code: str) -> str:
    claimed = require_root(record.get(field))
    body = {key: value for key, value in record.items() if key != field}
    require(root(body) == claimed, code)
    return claimed


def build_review_evidence_support(*, support_kind: str, support_id: str,
                                  subject_root: str, payload: dict[str, Any]) -> dict[str, Any]:
    require(support_kind in SUPPORT_KINDS and type(payload) is dict,
            "REVIEW_EVIDENCE_SUPPORT_INVALID")
    portable_payload = validate_portable_review_semantics(payload)
    body = {"schema": SUPPORT_RECORD_SCHEMA, "support_kind": support_kind,
            "support_id": _identifier(support_id, "REVIEW_EVIDENCE_SUPPORT_ID_INVALID"),
            "subject_root": require_root(subject_root), "payload": portable_payload,
            **BOUNDARY}
    return {**body, "support_root": root(body)}


def validate_review_evidence_support(value: Any) -> dict[str, Any]:
    item = exact_keys(value, {"schema", "support_kind", "support_id", "subject_root",
                              "payload", "standing", "authority_effect", "real_a5", "g0",
                              "support_root"})
    require(item["schema"] == SUPPORT_RECORD_SCHEMA
            and item["support_kind"] in SUPPORT_KINDS
            and type(item["payload"]) is dict
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "REVIEW_EVIDENCE_SUPPORT_INVALID")
    rebuilt = build_review_evidence_support(
        support_kind=item["support_kind"], support_id=item["support_id"],
        subject_root=item["subject_root"], payload=item["payload"])
    require(rebuilt == item, "REVIEW_EVIDENCE_SUPPORT_ROOT_INVALID")
    return deepcopy(item)


def _resolve_tool_supports(record: dict[str, Any], supports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    require(type(supports) is list and bool(supports),
            "REVIEW_EVIDENCE_TOOL_SUPPORTS_REQUIRED")
    rows = [validate_review_evidence_support(row) for row in supports]
    rows.sort(key=lambda row: row["support_root"])
    require(len({row["support_root"] for row in rows}) == len(rows)
            and all(row["subject_root"] == record["subject_root"] for row in rows),
            "REVIEW_EVIDENCE_TOOL_SUPPORT_INVALID")
    by_kind = {kind: [row for row in rows if row["support_kind"] == kind]
               for kind in SUPPORT_KINDS}
    producers = [row for row in by_kind["PRODUCER_ARTIFACT"]
                 if row["support_root"] == record["producer_artifact_root"]]
    environments = [row for row in by_kind["ENVIRONMENT"]
                    if row["support_root"] in record["invocation"]["environment_roots"]]
    outputs = [row for row in by_kind["SEMANTIC_OUTPUT"]
               if row["support_root"] == record["semantic_output_root"]]
    commands = [row for row in by_kind["COMMAND"]
                if row["payload"].get("command_id") == record["invocation"]["command_id"]]
    require(len(producers) == 1 and len(outputs) == 1 and len(commands) == 1
            and len(environments) == len(record["invocation"]["environment_roots"]),
            "REVIEW_EVIDENCE_TOOL_SUPPORT_UNRESOLVED")
    producer_payload = producers[0]["payload"]
    require(type(producer_payload.get("members")) is list
            and producer_payload.get("member_count") == len(producer_payload["members"]),
            "REVIEW_EVIDENCE_PRODUCER_INVALID")
    command = commands[0]["payload"]
    require(command.get("producer_artifact_root") == record["producer_artifact_root"]
            and type(command.get("argv")) is list and bool(command["argv"])
            and command.get("working_directory_policy") == "SUBJECT_ROOT",
            "REVIEW_EVIDENCE_COMMAND_INVALID")
    output = outputs[0]["payload"]
    require(output.get("check_id") == record["check_id"]
            and output.get("exit_code") == record["exit_code"]
            and output.get("status") == record["status"],
            "REVIEW_EVIDENCE_SEMANTIC_OUTPUT_INVALID")
    return rows


def build_review_tool_check(*, check_id: str, subject_root: str,
                            producer_artifact_root: str, command_id: str,
                            input_roots: list[str], environment_roots: list[str],
                            execution_ordinal: int,
                            predecessor_execution_root: str | None,
                            exit_code: int, semantic_output_root: str) -> dict[str, Any]:
    """Build a portable semantic receipt for one observed tool execution.

    Elapsed time, local paths, timestamps, and raw console bytes belong in a
    separately rooted diagnostic record.  Status is derived from the exit
    code, never asserted by the caller, and the producer is an exact artifact
    root rather than a label.
    """
    require(type(execution_ordinal) is int and execution_ordinal >= 0
            and type(exit_code) is int, "REVIEW_TOOL_CHECK_EXECUTION_INVALID")
    predecessor = (None if predecessor_execution_root is None
                   else require_root(predecessor_execution_root))
    inputs = sorted(set(require_root(value) for value in input_roots))
    environments = sorted(set(require_root(value) for value in environment_roots))
    require(bool(inputs), "REVIEW_TOOL_CHECK_INPUTS_REQUIRED")
    invocation = {
        "command_id": _identifier(command_id, "REVIEW_TOOL_CHECK_COMMAND_INVALID"),
        "input_roots": inputs,
        "environment_roots": environments,
        "execution_ordinal": execution_ordinal,
        "predecessor_execution_root": predecessor,
    }
    body = {
        "schema": TOOL_RECORD_SCHEMA,
        "check_id": _identifier(check_id, "REVIEW_TOOL_CHECK_ID_INVALID"),
        "subject_root": require_root(subject_root),
        "status": "PASS" if exit_code == 0 else "FAIL",
        "producer_artifact_root": require_root(producer_artifact_root),
        "invocation": invocation,
        "invocation_root": root(invocation),
        "exit_code": exit_code,
        "semantic_output_root": require_root(semantic_output_root),
        **BOUNDARY,
    }
    return {**body, "record_root": root(body)}


def validate_review_tool_check(value: Any) -> dict[str, Any]:
    item = exact_keys(value, {
        "schema", "check_id", "subject_root", "status",
        "producer_artifact_root", "invocation", "invocation_root", "exit_code",
        "semantic_output_root", "standing", "authority_effect", "real_a5", "g0",
        "record_root",
    })
    require(item["schema"] == TOOL_RECORD_SCHEMA
            and all(item[key] == expected for key, expected in BOUNDARY.items()),
            "REVIEW_EVIDENCE_TOOL_SCHEMA_INVALID")
    rebuilt = build_review_tool_check(
        check_id=item["check_id"], subject_root=item["subject_root"],
        producer_artifact_root=item["producer_artifact_root"],
        command_id=item["invocation"].get("command_id"),
        input_roots=item["invocation"].get("input_roots"),
        environment_roots=item["invocation"].get("environment_roots"),
        execution_ordinal=item["invocation"].get("execution_ordinal"),
        predecessor_execution_root=item["invocation"].get("predecessor_execution_root"),
        exit_code=item["exit_code"], semantic_output_root=item["semantic_output_root"])
    require(rebuilt == item, "REVIEW_EVIDENCE_TOOL_ROOT_INVALID")
    return deepcopy(item)


def _source_entries(source: Any, subject_root: str) -> tuple[str, list[dict[str, Any]]]:
    require(type(source) is dict, "REVIEW_EVIDENCE_SOURCE_INVALID")
    allowed = {"source_kind", "record", "support_records"}
    require(set(source).issubset(allowed) and {"source_kind", "record"}.issubset(source),
            "REVIEW_EVIDENCE_SOURCE_INVALID")
    item = deepcopy(source)
    kind = item["source_kind"]
    record = item["record"]
    require(type(record) is dict, "REVIEW_EVIDENCE_SOURCE_INVALID")
    entries: list[dict[str, Any]] = []
    if kind == "PUBLIC_QUALIFICATION":
        independence = "BUILDER"
        require(record.get("schema") == "mosaic.ucm.public-release-qualification.v0.1",
                "REVIEW_EVIDENCE_QUALIFICATION_SCHEMA_INVALID")
        evidence_root = _canonical_record_root(record, "root", "REVIEW_EVIDENCE_QUALIFICATION_ROOT_INVALID")
        require(record.get("source_manifest_root") == subject_root,
                "REVIEW_EVIDENCE_SUBJECT_MISMATCH")
        status = record.get("status")
        require(status in {"PASS", "FAIL"}, "REVIEW_EVIDENCE_STATUS_INVALID")
        check_ids = record.get("test_ids")
        require(type(check_ids) is list and check_ids == sorted(set(check_ids))
                and all(type(row) is str and row for row in check_ids)
                and record.get("test_count") == len(check_ids)
                and all(record.get(key) == value for key, value in BOUNDARY.items())
                and (status != "PASS" or all(record.get(key) == 0
                    for key in ("failures", "errors", "skips"))),
                "REVIEW_EVIDENCE_CHECK_DENOMINATOR_INVALID")
        entries.extend({"check_id": _identifier(check_id, "REVIEW_EVIDENCE_CHECK_ID_INVALID"),
                        "status": status, "independence": independence,
                        "evidence_root": evidence_root, "source_kind": kind}
                       for check_id in check_ids)
    elif kind == "FOCUSED_QUALIFICATION":
        independence = "BUILDER"
        schema = record.get("schema")
        require(schema in {"mosaic.ucm.focused-qualification.v0.1",
                           "mosaic.ucm.focused-qualification.v0.2"},
                "REVIEW_EVIDENCE_QUALIFICATION_SCHEMA_INVALID")
        evidence_root = _canonical_record_root(
            record, "qualification_root", "REVIEW_EVIDENCE_QUALIFICATION_ROOT_INVALID")
        require(record.get("subject_denominator_root") == subject_root,
                "REVIEW_EVIDENCE_SUBJECT_MISMATCH")
        require_root(record.get("dependency_denominator_root"))
        status = record.get("status")
        require(status in {"PASS", "FAIL"}, "REVIEW_EVIDENCE_STATUS_INVALID")
        if schema == "mosaic.ucm.focused-qualification.v0.2":
            outcomes = record.get("test_outcomes")
            require(type(outcomes) is list, "REVIEW_EVIDENCE_CHECK_DENOMINATOR_INVALID")
            check_ids = [row.get("test_id") for row in outcomes]
            require(all(type(row) is dict and row.get("outcome") in
                        {"PASS", "FAIL", "ERROR", "SKIP"} for row in outcomes),
                    "REVIEW_EVIDENCE_CHECK_DENOMINATOR_INVALID")
        else:
            check_ids = record.get("test_ids")
        require(type(check_ids) is list and check_ids == sorted(set(check_ids))
                and all(type(row) is str and row for row in check_ids)
                and record.get("test_count") == len(check_ids)
                and record.get("full_release_qualification") is False
                and all(record.get(key) == value for key, value in BOUNDARY.items())
                and (status != "PASS" or all(record.get(key) == 0
                    for key in ("failures", "errors", "skips"))),
                "REVIEW_EVIDENCE_CHECK_DENOMINATOR_INVALID")
        entries.extend({"check_id": _identifier(check_id, "REVIEW_EVIDENCE_CHECK_ID_INVALID"),
                        "status": status, "independence": independence,
                        "evidence_root": evidence_root, "source_kind": kind}
                       for check_id in check_ids)
    elif kind == "OPERATOR_COURT":
        independence = "OPERATOR"
        evidence_root = _canonical_record_root(record, "court_root", "REVIEW_EVIDENCE_COURT_ROOT_INVALID")
        require(record.get("subject_root") == subject_root,
                "REVIEW_EVIDENCE_SUBJECT_MISMATCH")
        require(record.get("builder_authored") is True
                and record.get("operator_executed") is True
                and all(record.get(key) == value for key, value in BOUNDARY.items()),
                "REVIEW_EVIDENCE_OPERATOR_PROVENANCE_INVALID")
        cases = record.get("cases")
        require(type(cases) is list and bool(cases), "REVIEW_EVIDENCE_CASES_INVALID")
        for case in cases:
            require(type(case) is dict and case.get("status") in {"PASS", "FAIL"}
                    and type(case.get("case_id")) is str, "REVIEW_EVIDENCE_CASE_INVALID")
            entries.append({"check_id": _identifier("court:" + case["case_id"], "REVIEW_EVIDENCE_CHECK_ID_INVALID"),
                            "status": case["status"], "independence": independence,
                            "evidence_root": evidence_root, "source_kind": kind})
    elif kind == "TOOL_CHECK":
        independence = "BUILDER"
        record = validate_review_tool_check(record)
        evidence_root = record["record_root"]
        require(record.get("subject_root") == subject_root
                and all(record.get(key) == value for key, value in BOUNDARY.items()),
                "REVIEW_EVIDENCE_SUBJECT_MISMATCH")
        if "support_records" in item:
            _resolve_tool_supports(record, item["support_records"])
        entries.append({"check_id": _identifier(record.get("check_id"), "REVIEW_EVIDENCE_CHECK_ID_INVALID"),
                        "status": record.get("status"), "independence": independence,
                        "evidence_root": evidence_root, "source_kind": kind})
    else:
        require(False, "REVIEW_EVIDENCE_SOURCE_KIND_UNSUPPORTED")
    return evidence_root, entries


def build_review_evidence_catalog(*, subject_root: str,
                                  sources: list[dict[str, Any]]) -> dict[str, Any]:
    subject = require_root(subject_root)
    require(type(sources) is list and bool(sources), "REVIEW_EVIDENCE_SOURCES_REQUIRED")
    source_roots: list[str] = []
    entries: list[dict[str, Any]] = []
    for source in sources:
        source_root, derived = _source_entries(source, subject)
        source_roots.append(source_root)
        entries.extend(derived)
    require(source_roots == sorted(set(source_roots)), "REVIEW_EVIDENCE_SOURCE_ROOTS_INVALID")
    entries.sort(key=lambda row: row["check_id"])
    check_ids = [row["check_id"] for row in entries]
    require(check_ids == sorted(set(check_ids)), "REVIEW_EVIDENCE_CHECK_DUPLICATE")
    body = {
        "schema": CATALOG_SCHEMA,
        "subject_root": subject,
        "source_roots": source_roots,
        "entries": entries,
        "entry_count": len(entries),
        **BOUNDARY,
    }
    return {**body, "catalog_root": root(body)}


def validate_review_evidence_catalog(value: Any, *, expected_catalog_root: str,
                                     expected_subject_root: str) -> dict[str, Any]:
    item = exact_keys(value, {"schema", "subject_root", "source_roots", "entries",
                              "entry_count", "standing", "authority_effect", "real_a5",
                              "g0", "catalog_root"})
    require(item["schema"] == CATALOG_SCHEMA
            and item["catalog_root"] == require_root(expected_catalog_root)
            and item["subject_root"] == require_root(expected_subject_root)
            and all(item[key] == value for key, value in BOUNDARY.items()),
            "REVIEW_EVIDENCE_CATALOG_INVALID")
    require(root({key: value for key, value in item.items() if key != "catalog_root"})
            == item["catalog_root"], "REVIEW_EVIDENCE_CATALOG_INVALID")
    require(item["source_roots"] == sorted(set(require_root(row) for row in item["source_roots"])),
            "REVIEW_EVIDENCE_SOURCE_ROOTS_INVALID")
    entries = item["entries"]
    require(type(entries) is list and len(entries) == item["entry_count"],
            "REVIEW_EVIDENCE_CHECK_DENOMINATOR_INVALID")
    normalized = []
    for row in entries:
        entry = exact_keys(row, {"check_id", "status", "independence", "evidence_root", "source_kind"})
        require(entry["status"] in {"PASS", "FAIL"} and entry["independence"] in INDEPENDENCE
                and entry["source_kind"] in {"PUBLIC_QUALIFICATION", "FOCUSED_QUALIFICATION",
                                             "OPERATOR_COURT", "TOOL_CHECK"},
                "REVIEW_EVIDENCE_ENTRY_INVALID")
        require(require_root(entry["evidence_root"]) in item["source_roots"],
                "REVIEW_EVIDENCE_SOURCE_UNRESOLVED")
        normalized.append({**entry, "check_id": _identifier(entry["check_id"], "REVIEW_EVIDENCE_CHECK_ID_INVALID")})
    require(normalized == sorted(normalized, key=lambda row: row["check_id"])
            and len({row["check_id"] for row in normalized}) == len(normalized),
            "REVIEW_EVIDENCE_CHECK_DENOMINATOR_INVALID")
    return deepcopy(item)


def rederive_review_evidence_catalog(*, catalog: dict[str, Any],
                                     sources: list[dict[str, Any]],
                                     expected_catalog_root: str,
                                     expected_subject_root: str) -> dict[str, Any]:
    """Rebuild a catalog from carried receipts at the point of use.

    ``expected_catalog_root`` must be supplied by the consuming contract; it
    is deliberately not read from ``catalog``.  Exact equality catches
    resealed entry, status, evidence-root, and independence-label changes.
    """
    expected = require_root(expected_catalog_root)
    subject = require_root(expected_subject_root)
    supplied = validate_review_evidence_catalog(
        catalog, expected_catalog_root=expected,
        expected_subject_root=subject)
    rebuilt = build_review_evidence_catalog(subject_root=subject, sources=sources)
    require(rebuilt["catalog_root"] == expected,
            "REVIEW_EVIDENCE_DERIVED_ROOT_MISMATCH")
    require(rebuilt == supplied, "REVIEW_EVIDENCE_DERIVATION_MISMATCH")
    return rebuilt


def resolve_review_check(*, catalog: dict[str, Any], expected_catalog_root: str,
                         expected_subject_root: str, check_id: str,
                         evidence_roots: list[str], minimum_independence: str) -> dict[str, Any]:
    value = validate_review_evidence_catalog(catalog,
        expected_catalog_root=expected_catalog_root,
        expected_subject_root=expected_subject_root)
    require(minimum_independence in INDEPENDENCE, "REVIEW_EVIDENCE_INDEPENDENCE_INVALID")
    matches = [row for row in value["entries"] if row["check_id"] == check_id]
    require(len(matches) == 1, "REVIEW_EVIDENCE_CHECK_UNRESOLVED")
    match = matches[0]
    require(match["status"] == "PASS", "REVIEW_EVIDENCE_CHECK_NOT_PASS")
    require(INDEPENDENCE[match["independence"]] >= INDEPENDENCE[minimum_independence],
            "REVIEW_EVIDENCE_INDEPENDENCE_INSUFFICIENT")
    roots = sorted(set(require_root(row) for row in evidence_roots))
    require(match["evidence_root"] in roots, "REVIEW_EVIDENCE_ROOT_UNRESOLVED")
    return deepcopy(match)


def resolve_review_tool_execution(*, sources: list[dict[str, Any]], check_id: str,
                                  evidence_root: str) -> dict[str, Any]:
    """Resolve a tool check to its carried producer and invocation receipt."""
    expected = require_root(evidence_root)
    matches = []
    for source in sources:
        if (type(source) is dict and source.get("source_kind") == "TOOL_CHECK"
                and type(source.get("record")) is dict
                and source["record"].get("check_id") == check_id):
            record = validate_review_tool_check(source["record"])
            if record["record_root"] == expected:
                supports = _resolve_tool_supports(record, source.get("support_records"))
                matches.append({"record": record, "support_records": supports})
    require(len(matches) == 1, "REVIEW_EVIDENCE_TOOL_EXECUTION_UNRESOLVED")
    return deepcopy(matches[0])
