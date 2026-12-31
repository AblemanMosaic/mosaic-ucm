"""Reusable behavioral controls for builder-authored operator courts."""
from __future__ import annotations

from pathlib import Path, PurePosixPath
import hashlib
from typing import Any, Callable

from uclop.canonical import Refusal, canonical_bytes, require, require_root, root

from .pippi_global import BOUNDARY


def verify_closed_tree(*, tree_root: Path, manifest: dict[str, Any],
                       manifest_root_field: str = "manifest_root",
                       allowed_unlisted_paths: tuple[str, ...] = ("KIT-MANIFEST.json",)) -> dict[str, Any]:
    base = Path(tree_root).resolve()
    claimed = require_root(manifest.get(manifest_root_field))
    body = {key: value for key, value in manifest.items() if key != manifest_root_field}
    require(root(body) == claimed, "OPERATOR_CONTROL_MANIFEST_ROOT_INVALID")
    members = manifest.get("members")
    require(type(members) is list and manifest.get("member_count") == len(members),
            "OPERATOR_CONTROL_MEMBER_DENOMINATOR_INVALID")
    expected: set[str] = set()
    total_bytes = 0
    for row in members:
        require(type(row) is dict and set(row) == {"path", "sha256", "bytes"},
                "OPERATOR_CONTROL_MEMBER_INVALID")
        path = PurePosixPath(row["path"])
        require(not path.is_absolute() and ".." not in path.parts and str(path) not in {"", "."},
                "OPERATOR_CONTROL_MEMBER_PATH_INVALID")
        name = path.as_posix()
        require(name not in expected, "OPERATOR_CONTROL_MEMBER_DUPLICATE")
        expected.add(name)
        source = base.joinpath(*path.parts)
        require(source.is_file() and not source.is_symlink(),
                "OPERATOR_CONTROL_MEMBER_MISSING", detail=name)
        raw = source.read_bytes(); total_bytes += len(raw)
        require(len(raw) == row["bytes"]
                and hashlib.sha256(raw).hexdigest() == row["sha256"],
                "OPERATOR_CONTROL_MEMBER_HASH_MISMATCH", detail=name)
    observed = {path.relative_to(base).as_posix() for path in base.rglob("*")
                if path.is_file() and not path.is_symlink()}
    allowed = expected | set(allowed_unlisted_paths)
    missing = sorted(expected - observed)
    extra = sorted(observed - allowed)
    detail = "missing=" + ",".join(missing[:8]) + ";extra=" + ",".join(extra[:8])
    require(observed == allowed, "OPERATOR_CONTROL_MEMBER_SET_MISMATCH",
            detail=detail)
    result_body = {
        "schema": "mosaic.ucm.operator-custody-control.v0.1",
        "manifest_root": claimed, "member_count": len(expected),
        "total_bytes": total_bytes, "status": "PASS", **BOUNDARY,
    }
    return {**result_body, "control_root": root(result_body)}


def verify_no_python_bytecode_residue(*, tree_root: Path) -> dict[str, Any]:
    """Prove imports did not mutate an exact operator envelope with bytecode caches."""
    base = Path(tree_root).resolve()
    residue = sorted(
        path.relative_to(base).as_posix()
        for path in base.rglob("*")
        if path.is_file() and not path.is_symlink()
        and ("__pycache__" in path.parts
             or path.suffix.casefold() in {".pyc", ".pyo"})
    )
    require(not residue, "OPERATOR_CONTROL_BYTECODE_RESIDUE",
            detail=",".join(residue[:8]))
    body = {
        "schema": "mosaic.ucm.operator-bytecode-residue-control.v0.1",
        "residue_count": 0, "status": "PASS", **BOUNDARY,
    }
    return {**body, "control_root": root(body)}


def require_exact_refusal(action: Callable[[], Any], *, expected_code: str) -> dict[str, Any]:
    require(type(expected_code) is str and bool(expected_code),
            "OPERATOR_CONTROL_EXPECTED_REFUSAL_INVALID")
    try:
        action()
    except Refusal as error:
        require(error.code == expected_code, "OPERATOR_CONTROL_WRONG_REFUSAL",
                detail=error.code)
        body = {"schema": "mosaic.ucm.operator-refusal-control.v0.1",
                "expected_code": expected_code, "observed_code": error.code,
                "status": "PASS", **BOUNDARY}
        return {**body, "control_root": root(body)}
    require(False, "OPERATOR_CONTROL_REFUSAL_NOT_OBSERVED")


def build_operator_case_result(*, case_id: str, status: str,
                               expected_code: str | None,
                               observed_code: str | None,
                               evidence_root: str) -> dict[str, Any]:
    """Build a successor court case that preserves typed refusal evidence."""
    require(type(case_id) is str and bool(case_id) and case_id == case_id.strip(),
            "OPERATOR_CASE_ID_INVALID")
    require(status in {"PASS", "FAIL"}, "OPERATOR_CASE_STATUS_INVALID")
    require((expected_code is None or (type(expected_code) is str and bool(expected_code)))
            and (observed_code is None or (type(observed_code) is str and bool(observed_code))),
            "OPERATOR_CASE_CODE_INVALID")
    if expected_code is not None:
        require(status != "PASS" or observed_code == expected_code,
                "OPERATOR_CASE_REFUSAL_CODE_MISMATCH")
    body = {
        "schema": "mosaic.ucm.operator-case-result.v0.2",
        "case_id": case_id,
        "status": status,
        "expected_code": expected_code,
        "observed_code": observed_code,
        "evidence_root": require_root(evidence_root),
        **BOUNDARY,
    }
    return {**body, "case_root": root(body)}


def validate_operator_case_result(value: Any) -> dict[str, Any]:
    require(type(value) is dict and set(value) == {
        "schema", "case_id", "status", "expected_code", "observed_code",
        "evidence_root", "standing", "authority_effect", "real_a5", "g0",
        "case_root"}, "OPERATOR_CASE_INVALID")
    rebuilt = build_operator_case_result(
        case_id=value["case_id"], status=value["status"],
        expected_code=value["expected_code"], observed_code=value["observed_code"],
        evidence_root=value["evidence_root"])
    require(value == rebuilt, "OPERATOR_CASE_DERIVATION_MISMATCH")
    return dict(value)
